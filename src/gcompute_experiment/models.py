from __future__ import annotations

from dataclasses import dataclass

from gcompute_experiment.data import VOCAB_SIZE


@dataclass(frozen=True)
class ModelConfig:
    vocab_size: int = VOCAB_SIZE
    dim: int = 64
    hidden_dim: int = 128
    expert_count: int = 8
    team_size: int = 3
    rounds: int = 2
    message_dim: int = 32


def build_model(torch, nn, model_name: str, config: ModelConfig):
    if model_name == "dense":
        return DenseLm(nn, config)
    if model_name == "moe":
        return VanillaMoeLm(torch, nn, config)
    if model_name == "team_moe":
        return TeamMoeLm(torch, nn, config)
    raise ValueError(f"unknown model: {model_name}")


class ExpertBlock:
    def __init__(self, nn, dim: int, hidden_dim: int):
        self.module = nn.Sequential(
            nn.Linear(dim, hidden_dim),
            nn.GELU(),
            nn.Linear(hidden_dim, dim),
        )


class DenseLm:
    def __new__(cls, nn, config: ModelConfig):
        class _DenseLm(nn.Module):
            def __init__(self):
                super().__init__()
                self.embedding = nn.Embedding(config.vocab_size, config.dim)
                self.block = nn.Sequential(
                    nn.Linear(config.dim, config.hidden_dim),
                    nn.GELU(),
                    nn.Linear(config.hidden_dim, config.dim),
                )
                self.norm = nn.LayerNorm(config.dim)
                self.head = nn.Linear(config.dim, config.vocab_size)

            def forward(self, tokens):
                hidden = self.embedding(tokens)
                hidden = hidden + self.block(hidden)
                return self.head(self.norm(hidden)), {}

        return _DenseLm()


class VanillaMoeLm:
    def __new__(cls, torch, nn, config: ModelConfig):
        class _VanillaMoeLm(nn.Module):
            def __init__(self):
                super().__init__()
                self.embedding = nn.Embedding(config.vocab_size, config.dim)
                self.router = nn.Linear(config.dim, config.expert_count)
                self.experts = nn.ModuleList(
                    [ExpertBlock(nn, config.dim, config.hidden_dim).module for _ in range(config.expert_count)]
                )
                self.norm = nn.LayerNorm(config.dim)
                self.head = nn.Linear(config.dim, config.vocab_size)

            def forward(self, tokens):
                hidden = self.embedding(tokens)
                route_logits = self.router(hidden)
                route_weights = route_logits.softmax(dim=-1)
                expert_outputs = torch.stack([expert(hidden) for expert in self.experts], dim=-2)
                mixed = (expert_outputs * route_weights.unsqueeze(-1)).sum(dim=-2)
                utilization = route_weights.mean(dim=(0, 1))
                return self.head(self.norm(hidden + mixed)), {"expert_utilization": utilization.detach()}

        return _VanillaMoeLm()


class TeamMoeLm:
    def __new__(cls, torch, nn, config: ModelConfig):
        class _TeamMoeLm(nn.Module):
            def __init__(self):
                super().__init__()
                self.embedding = nn.Embedding(config.vocab_size, config.dim)
                self.team_router = nn.Linear(config.dim, config.expert_count)
                self.experts = nn.ModuleList(
                    [ExpertBlock(nn, config.dim, config.hidden_dim).module for _ in range(config.expert_count)]
                )
                self.message_out = nn.Linear(config.dim, config.message_dim)
                self.message_in = nn.Linear(config.message_dim, config.dim)
                self.message_gate = nn.Linear(config.dim, 1)
                self.judge = ExpertBlock(nn, config.dim, config.hidden_dim).module
                self.norm = nn.LayerNorm(config.dim)
                self.head = nn.Linear(config.dim, config.vocab_size)

            def forward(self, tokens):
                hidden = self.embedding(tokens)
                sequence_state = hidden.mean(dim=1)
                route_logits = self.team_router(sequence_state)
                team = route_logits.topk(config.team_size, dim=-1).indices
                worker_state, message_gate_mean = self._run_workers(hidden, team)
                judged = self.judge(worker_state.mean(dim=2))
                return self.head(self.norm(hidden + judged)), {
                    "team_indices": team.detach(),
                    "message_gate_mean": message_gate_mean.detach(),
                }

            def _run_workers(self, hidden, team):
                batch_size, sequence_length, _ = hidden.shape
                states = []
                for slot in range(config.team_size):
                    expert_outputs = []
                    for batch_index in range(batch_size):
                        expert_index = int(team[batch_index, slot].item())
                        expert_outputs.append(self.experts[expert_index](hidden[batch_index : batch_index + 1]))
                    states.append(torch.cat(expert_outputs, dim=0))
                worker_state = torch.stack(states, dim=2)
                gate_means = []
                for _ in range(config.rounds):
                    messages = self.message_out(worker_state).mean(dim=2, keepdim=True)
                    gate = torch.sigmoid(self.message_gate(worker_state))
                    worker_state = worker_state + gate * self.message_in(messages)
                    gate_means.append(gate.mean())
                if not gate_means:
                    return worker_state, worker_state.new_empty((0,))
                return worker_state, torch.stack(gate_means)

        return _TeamMoeLm()
