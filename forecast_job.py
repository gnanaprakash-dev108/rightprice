"""Stage 6: one training of the yarn forecast, in a process of its own (started by rules/forecast.py start(), so no page
of the web app waits for it). Run: python forecast_job.py <training id>. It reads the data kept in the database
(DATABASE_URL, as the app does), trains and backtests every model (forecast.py), and stores the result on that training."""
import os
import sys

os.environ.setdefault("OMP_NUM_THREADS", "1")


def main(rid):
    from rules import forecast
    forecast.train(int(rid))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
