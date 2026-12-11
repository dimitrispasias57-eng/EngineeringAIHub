import csv
import hashlib
from pathlib import Path

from pydantic import Field

from ..contracts import Metric, Output, Schema, Tool

ARCHIVE = Path(__file__).resolve().parents[1] / "data" / "paired.csv"
DIGEST = "f466c8fd82907754703295896e5825d00145900a324d388db36ffb86b28df62f"


class Condition(Schema):
    condition: str = Field(
        pattern=r"^c(?:0[0-9]|1[0-9]|2[0-3])$",
        description="Public synthetic condition c00–c23",
    )


def execute(p):
    if hashlib.sha256(ARCHIVE.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Archived evidence checksum mismatch")
    with ARCHIVE.open(newline="") as stream:
        row = next(
            row for row in csv.DictReader(stream) if row["condition_id"] == p.condition
        )
    delta = float(row["mean_iou_delta_local_minus_otsu"])
    return Output(
        summary=f"Archived public result for {p.condition}: local Gaussian minus Otsu mean overlap {delta:+.4f} over {row['n']} synthetic images.",
        metrics=[
            Metric(label=label, value=float(row[key]), unit="IoU")
            for label, key in [
                ("Mean paired difference", "mean_iou_delta_local_minus_otsu"),
                ("95% interval: lower", "bootstrap_95_low"),
                ("95% interval: upper", "bootstrap_95_high"),
            ]
        ],
        details={
            "archive_sha256": DIGEST,
            "paired_images": int(row["n"]),
            "local_wins": int(row["local_wins"]),
            "otsu_wins": int(row["otsu_wins"]),
            "ties": int(row["ties"]),
        },
    )


TOOL = Tool(
    "MicroStructAI",
    "Read public synthetic segmentation evidence",
    Condition,
    execute,
    "0b945bb / paired.csv",
    "Archive lookup only. New image analysis, clinical diagnosis and mechanical-property inference are unavailable.",
    "https://github.com/dimitrispasias57-eng/microstructai-reproducible-benchmark/blob/0b945bbb2fefdddc1bc5f75c71b171113198803b/results/reference/paired.csv",
)
