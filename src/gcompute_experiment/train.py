from __future__ import annotations

import argparse
import json
import math
import time

from gcompute_experiment.data import generate_sequences, make_batch
from gcompute_experiment.models import ModelConfig, build_model


def import_torch():
    try:
        import torch
        from torch import nn
    except ImportError as exc:
        raise SystemExit("PyTorch is required for training. Install with the `train` extra or run in Colab.") from exc
    return torch, nn


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", choices=["dense", "moe", "team_moe"], default="team_moe")
    parser.add_argument("--steps", type=int, default=None)
    parser.add_argument("--budget-minutes", type=float, default=None)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--sequence-length", type=int, default=64)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--json", action="store_true")
    return parser


def train(args: argparse.Namespace) -> dict:
    torch, nn = import_torch()
    torch.manual_seed(args.seed)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    config = ModelConfig()
    model = build_model(torch, nn, args.model, config).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=3e-4)
    train_sequences = generate_sequences(512, args.sequence_length, seed=args.seed)
    val_sequences = generate_sequences(128, args.sequence_length, seed=args.seed + 1000)
    deadline = time.time() + args.budget_minutes * 60 if args.budget_minutes else None
    steps = args.steps or 1000000
    losses: list[float] = []
    started = time.time()

    for step in range(steps):
        if deadline is not None and time.time() >= deadline:
            break
        model.train()
        batch = make_batch(torch, train_sequences, step * args.batch_size, args.batch_size, device)
        logits, _ = model(batch.inputs)
        loss = nn.functional.cross_entropy(logits.reshape(-1, config.vocab_size), batch.targets.reshape(-1))
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        optimizer.step()
        losses.append(float(loss.detach().cpu()))

    val_loss = evaluate(torch, nn, model, config, val_sequences, args.batch_size, device)
    return {
        "model": args.model,
        "device": device,
        "seed": args.seed,
        "steps": len(losses),
        "train_loss": losses[-1] if losses else None,
        "val_loss": val_loss,
        "perplexity": math.exp(min(val_loss, 20.0)),
        "runtime_seconds": time.time() - started,
    }


def evaluate(torch, nn, model, config: ModelConfig, sequences, batch_size: int, device: str) -> float:
    model.eval()
    losses = []
    with torch.no_grad():
        for offset in range(0, min(len(sequences), batch_size * 4), batch_size):
            batch = make_batch(torch, sequences, offset, batch_size, device)
            logits, _ = model(batch.inputs)
            loss = nn.functional.cross_entropy(logits.reshape(-1, config.vocab_size), batch.targets.reshape(-1))
            losses.append(float(loss.detach().cpu()))
    return sum(losses) / len(losses)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    metrics = train(args)
    if args.json:
        print(json.dumps(metrics, sort_keys=True))
    else:
        for key, value in metrics.items():
            print(f"{key}: {value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

