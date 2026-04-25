from __future__ import annotations

import random
from dataclasses import dataclass


VOCAB_SIZE = 64


@dataclass(frozen=True)
class Batch:
    inputs: "object"
    targets: "object"


def generate_sequences(count: int, length: int, seed: int = 1) -> list[list[int]]:
    rng = random.Random(seed)
    sequences: list[list[int]] = []
    for index in range(count):
        mode = index % 4
        start = rng.randrange(VOCAB_SIZE)
        step = rng.choice([1, 2, 3, 5, 8])
        sequence = []
        for position in range(length + 1):
            if mode == 0:
                token = (start + position * step) % VOCAB_SIZE
            elif mode == 1:
                token = (start + (position * position + step)) % VOCAB_SIZE
            elif mode == 2:
                token = (start ^ (position * step)) % VOCAB_SIZE
            else:
                token = (start + sequence[-1] + step) % VOCAB_SIZE if sequence else start
            sequence.append(token)
        sequences.append(sequence)
    return sequences


def make_batch(torch, sequences: list[list[int]], offset: int, batch_size: int, device: str) -> Batch:
    chosen = [sequences[(offset + index) % len(sequences)] for index in range(batch_size)]
    tensor = torch.tensor(chosen, dtype=torch.long, device=device)
    return Batch(inputs=tensor[:, :-1], targets=tensor[:, 1:])

