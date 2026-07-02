"""审核 CLI：python -m src.review.cli [list|approve|reject] ..."""

import argparse

from src.review import service
from src.storage.db import session_scope


def main() -> None:
    parser = argparse.ArgumentParser(prog="review", description="人工审核卡点 CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list", help="列出待审内容")

    approve_p = sub.add_parser("approve", help="通过审核并生成发布任务")
    approve_p.add_argument("content_id")
    approve_p.add_argument("--note", default=None)

    reject_p = sub.add_parser("reject", help="驳回内容")
    reject_p.add_argument("content_id")
    reject_p.add_argument("--note", default=None)

    args = parser.parse_args()

    with session_scope() as session:
        if args.command == "list":
            items = service.list_pending(session)
            if not items:
                print("无待审内容")
            for item in items:
                platforms = ",".join(p.value for p in item.target_platforms)
                print(f"{item.id}  [{item.content_type.value}] {item.title}  -> {platforms}")
        elif args.command == "approve":
            tasks = service.approve(session, args.content_id, args.note)
            print(f"已通过，生成 {len(tasks)} 个发布任务：")
            for task in tasks:
                print(f"  {task.id}  {task.platform.value}  {task.status.value}")
        elif args.command == "reject":
            service.reject(session, args.content_id, args.note)
            print("已驳回")


if __name__ == "__main__":
    main()
