"""Compare regenerated results/ with the committed files (git HEAD).

Markdown reports and charts must be byte-identical. In CSV and JSON files a number may differ by one
unit in its last printed decimal (or 1e-9 if that is larger), because processors round the last digit
differently. Text, row order and row count must still match exactly.
"""
import re
import subprocess
import sys

FLOOR = 1e-9
NUMBER = re.compile(r"-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?")


def allowed(text: str) -> float:
    """Tolerance for one printed number; integers and exponent notation only get the 1e-9 floor."""
    if "." not in text or "e" in text.lower():
        return FLOOR
    return max(FLOOR, 1.01 * 10.0 ** -len(text.split(".")[1]))


def same_up_to_rounding(old: str, new: str) -> bool:
    if NUMBER.sub("#", old) != NUMBER.sub("#", new):
        return False
    return all(abs(float(a) - float(b)) <= min(allowed(a), allowed(b))
               for a, b in zip(NUMBER.findall(old), NUMBER.findall(new), strict=True)
               if a != b)


def git(*args: str) -> str:
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def main() -> int:
    bad = []
    for line in git("status", "--porcelain", "--", "results/").splitlines():
        status, path = line[:2], line[3:]
        if status == " M" and path.endswith((".csv", ".json")):
            with open(path, encoding="utf-8", newline="") as f:
                if same_up_to_rounding(git("show", f"HEAD:{path}"), f.read()):
                    print(f"{path}: same up to last-digit rounding")
                    continue
        bad.append(line)
    if bad:
        print("Outputs differ from what is committed:", *bad, sep="\n")
        return 1
    print("Outputs match what is committed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
