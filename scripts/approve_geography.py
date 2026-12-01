"""Create an approval request or apply an explicitly authorized approval record."""
import argparse
import json
from pathlib import Path
from worldforge import MAPS, load_atlas


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("request","apply"))
    parser.add_argument("output",type=Path,help="New output file. Apply writes to maps/approvals.")
    parser.add_argument("--group",action="append",required=True)
    parser.add_argument("--revision",required=True)
    parser.add_argument("--approval-ref",help="Explicit player approval message or decision reference")
    args=parser.parse_args()
    data=load_atlas(True)
    if args.revision!=data["revision"] or not set(args.group)<=set(data["groups"]):
        parser.error("Wrong revision or unknown approval group")
    if args.action=="apply":
        if not args.approval_ref or args.output.resolve().parent!=(MAPS/"approvals").resolve() or args.output.suffix!=".json":
            parser.error("Apply requires explicit approval evidence and a new maps/approvals JSON path")
        from worldforge import PROPOSAL, approved, read
        if set(args.group)&approved(read(MAPS/"catalog.json"),read(PROPOSAL)).keys():
            parser.error("A group has already been approved")
        args.approval_ref=args.approval_ref.strip()
        if not args.approval_ref:
            parser.error("Approval evidence cannot be empty")
    checkpoint={k:v for k,v in data["checkpoint"].items() if k!="featureId"}
    with args.output.open("x") as stream:
        json.dump(dict(proposalId=data["proposalId"],revision=data["revision"],groups=sorted(set(args.group)),
            status="approved" if args.action=="apply" else "requested",approvalRef=args.approval_ref or "",
            checkpoint=checkpoint),stream,ensure_ascii=False,indent=2)
        stream.write("\n")


if __name__=="__main__":
    main()
