from __future__ import annotations

import argparse

from rapn.campaign.config import load_campaign_config
from rapn.campaign.runner import run_campaign


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="rapn-campaign",
        description="Run a campaign containing multiple RAPN Monte Carlo scenarios.",
    )
    parser.add_argument("--config", required=True, help="Path to campaign YAML configuration.")
    parser.add_argument(
        "--output-dir",
        help="Override campaign output directory.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate and expand scenario paths/configurations without running simulations.",
    )
    parser.add_argument(
        "--runs",
        type=int,
        help="Override repeated runs per parameter set for every scenario (useful for smoke tests).",
    )
    parser.add_argument(
        "--steps",
        type=int,
        help="Override simulation step limit for every scenario (useful for smoke tests).",
    )
    parser.add_argument(
        "--workers",
        help="Override worker count for every scenario, e.g. 1, auto, or auto-1.",
    )
    parser.add_argument(
        "--scenario",
        action="append",
        dest="scenarios",
        help=(
            "Run only the named scenario. Repeat the option to select multiple "
            "scenarios. By default all scenarios are run."
        ),
    )
    parser.add_argument(
        "--list-scenarios",
        action="store_true",
        help="List scenario names from the campaign and exit.",
    )
    args = parser.parse_args()

    campaign = load_campaign_config(args.config)

    if args.list_scenarios:
        for scenario in campaign["scenarios"]:
            print(scenario["name"])
        return

    if args.scenarios:
        requested = set(args.scenarios)
        available = {str(s["name"]) for s in campaign["scenarios"]}
        missing = sorted(requested - available)
        if missing:
            parser.error(
                "unknown campaign scenario(s): "
                + ", ".join(missing)
                + "; available: "
                + ", ".join(sorted(available))
            )
        campaign["scenarios"] = [
            scenario for scenario in campaign["scenarios"] if str(scenario["name"]) in requested
        ]
    if args.output_dir is not None:
        from pathlib import Path

        campaign["output_dir"] = Path(args.output_dir).resolve()
    if args.runs is not None:
        campaign["runs"] = args.runs
    if args.steps is not None:
        campaign["steps"] = args.steps
    if args.workers is not None:
        try:
            campaign["workers"] = int(args.workers)
        except ValueError:
            campaign["workers"] = args.workers

    rows = run_campaign(campaign, dry_run=args.dry_run)

    print("\n[Campaign] Summary")
    for row in rows:
        if args.dry_run:
            print(f"- {row['scenario']}: {row['model']} -> {row['output_dir']}")
        else:
            print(
                f"- {row['scenario']}: runs={row['total_runs']}, "
                f"success={row['success_rate']:.3f}, output={row['output_dir']}"
            )

    if not args.dry_run:
        print(f"Campaign summary: {campaign['output_dir']}/campaign_summary.csv")


if __name__ == "__main__":
    main()
