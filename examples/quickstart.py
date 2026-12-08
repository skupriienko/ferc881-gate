"""Quickstart example for ferc881-gate."""

from ferc881_gate import validate_temperature_curve


def main() -> None:
    points = [
        {"temp_f": 32.0, "rating_mva": 420.0},
        {"temp_f": 68.0, "rating_mva": 380.0},
        {"temp_f": 95.0, "rating_mva": 340.0},
    ]
    ok, msg = validate_temperature_curve(points)
    print(f"Curve valid: {ok} | Detail: {msg}")


if __name__ == "__main__":
    main()
