"""Create an approval request or apply an explicitly authorized approval record."""
import argparse
import json
from pathlib import Path
from worldforge import ACTIVE_EDITION, EDITIONS, MAPS, approved, check_dependencies, edition_inputs, load_atlas


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("request","apply","reject","request-changes"))
    parser.add_argument("output",type=Path,help="New output file. Apply writes to maps/approvals.")
    parser.add_argument("--group",action="append",required=True)
    parser.add_argument("--revision",required=True)
    parser.add_argument("--approval-ref",help="Explicit player approval message or decision reference")
    parser.add_argument("--edition",choices=EDITIONS,default=ACTIVE_EDITION)
    parser.add_argument("--reason",help="Review feedback for rejection or requested changes")
    args=parser.parse_args()
    data=load_atlas(True,edition=args.edition)
    if args.revision!=data["revision"] or not set(args.group)<=set(data["groups"]):
        parser.error("Wrong revision or unknown approval group")
    if args.action=="apply":
        if not args.approval_ref or args.output.resolve().parent!=(MAPS/"approvals").resolve() or args.output.suffix!=".json":
            parser.error("Apply requires explicit approval evidence and a new maps/approvals JSON path")
        catalog,proposal=edition_inputs(args.edition)
        existing=approved(catalog,proposal)
        if set(args.group)&existing.keys():
            parser.error("A group has already been approved")
        try:
            check_dependencies(proposal,set(existing)|set(args.group))
        except ValueError as error:
            parser.error(str(error))
        args.approval_ref=args.approval_ref.strip()
        if not args.approval_ref:
            parser.error("Approval evidence cannot be empty")
        if args.edition==ACTIVE_EDITION:
            from validate_maps import validate
            validate(args.edition)
    elif args.output.resolve().parent==(MAPS/"approvals").resolve():
        parser.error("Review feedback must be stored outside the applied approvals directory")
    if args.action in {"reject","request-changes"} and not (args.reason or "").strip():
        parser.error("Review feedback requires --reason")
    statuses={"apply":"approved","request":"requested","reject":"rejected","request-changes":"changes-requested"}
    checkpoint={k:v for k,v in data["checkpoint"].items() if k!="featureId"}
    with args.output.open("x") as stream:
        json.dump(dict(proposalId=data["proposalId"],revision=data["revision"],groups=sorted(set(args.group)),
            status=statuses[args.action],approvalRef=args.approval_ref or "",
            checkpoint=checkpoint,reason=args.reason),stream,ensure_ascii=False,indent=2)
        stream.write("\n")


if __name__=="__main__":
    main()
