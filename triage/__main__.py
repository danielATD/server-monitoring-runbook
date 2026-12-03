"""python -m triage note|handover|tree|locate  (see README)."""
import argparse
import sys
from datetime import datetime

from . import notes, tree


def main(argv=None):
    ap = argparse.ArgumentParser(prog="triage")
    sub = ap.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("note", help="incident note for one alert, or every alert with --all")
    n.add_argument("alerts")
    n.add_argument("--id")
    n.add_argument("--all", action="store_true")
    n.add_argument("--done", action="append", help="a step already done, can repeat")
    n.add_argument("--now")
    h = sub.add_parser("handover", help="shift handover from the open alerts")
    h.add_argument("alerts")
    h.add_argument("--shift", default="current shift")
    h.add_argument("--now")
    sub.add_parser("tree", help="print the fault domain tree as Markdown")
    lo = sub.add_parser("locate", help="walk the tree with answers, for example start=no console=yes")
    lo.add_argument("answers", nargs="+")
    lo.add_argument("--start", default="start")
    a = ap.parse_args(argv)

    if a.cmd == "tree":
        sys.stdout.write(tree.markdown())
        return 0
    if a.cmd == "locate":
        ans = {}
        for pair in a.answers:
            k, _, v = pair.partition("=")
            ans[k] = v.lower() in ("yes", "y", "true", "1")
        try:
            path, layer = tree.locate(ans, a.start)
        except ValueError as err:
            print(err, file=sys.stderr)
            return 2
        for node, yes in path:
            print(f"{node}: {tree.NODES[node]['q']} {'yes' if yes else 'no'}")
        print(f"\nLayer: {layer}. {tree.LAYERS[layer]}")
        return 0

    alerts = notes.load_alerts(a.alerts)
    hosts = notes.load_hosts()
    now = datetime.fromisoformat(a.now) if a.now else datetime.now().astimezone()
    if a.cmd == "handover":
        sys.stdout.write(notes.handover(alerts, hosts, a.shift, now))
        return 0
    chosen = alerts if a.all else [x for x in alerts if x["id"] == a.id]
    if not chosen:
        print("no alert matched; use --id or --all", file=sys.stderr)
        return 2
    for x in chosen:
        sys.stdout.write("```\n" + notes.note(x, hosts, a.done, now) + "```\n\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
