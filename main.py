import argparse
from datetime import date
from lms.config import load_config
from lms.database import Database
from lms.service import LibraryService
from lms.features import run_experiment


def build_parser():
    parser = argparse.ArgumentParser(description="Library Management System")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init")
    sub.add_parser("demo")
    sub.add_parser("stats")
    sub.add_parser("list-books")
    sub.add_parser("list-members")
    train = sub.add_parser("train")
    train.add_argument("--rows", type=int, default=None)
    book = sub.add_parser("add-book")
    book.add_argument("--isbn", required=True)
    book.add_argument("--title", required=True)
    book.add_argument("--author", required=True)
    book.add_argument("--copies", type=int, default=1)
    member = sub.add_parser("add-member")
    member.add_argument("--name", required=True)
    member.add_argument("--email", required=True)
    checkout = sub.add_parser("checkout")
    checkout.add_argument("--isbn", required=True)
    checkout.add_argument("--member-id", type=int, required=True)
    checkout.add_argument("--days", type=int, default=14)
    ret = sub.add_parser("return-book")
    ret.add_argument("--loan-id", type=int, required=True)
    return parser


def main():
    args = build_parser().parse_args()
    cfg = load_config()
    db = Database(cfg["database_path"])
    service = LibraryService(db)
    try:
        if args.command == "init":
            db.initialize()
            print(f"Database ready: {cfg['database_path']}")
        elif args.command == "demo":
            db.initialize()
            if not db.get_book("9780000000001"):
                service.add_book("9780000000001", "The Sample Library", "A. Author", 2)
            if not db.get_member_by_email("reader@example.com"):
                service.add_member("Demo Reader", "reader@example.com")
            member = db.get_member_by_email("reader@example.com")
            loan = service.checkout("9780000000001", member["id"], 14)
            print(f"Demo checkout complete. Loan ID: {loan}")
            print("Run `python main.py stats` to view inventory.")
        elif args.command == "add-book":
            print(f"Added book ID: {service.add_book(args.isbn, args.title, args.author, args.copies)}")
        elif args.command == "add-member":
            print(f"Added member ID: {service.add_member(args.name, args.email)}")
        elif args.command == "checkout":
            print(f"Created loan ID: {service.checkout(args.isbn, args.member_id, args.days)}")
        elif args.command == "return-book":
            service.return_book(args.loan_id)
            print("Book returned successfully.")
        elif args.command == "list-books":
            for row in db.list_books():
                print(f"{row['isbn']} | {row['title']} | available {row['available_copies']}/{row['total_copies']}")
        elif args.command == "list-members":
            for row in db.list_members():
                print(f"{row['id']} | {row['name']} | {row['email']}")
        elif args.command == "stats":
            print(json_stats(service.stats()))
        elif args.command == "train":
            result = run_experiment(cfg, rows=args.rows)
            print(json_stats(result))
    except (ValueError, LookupError, RuntimeError) as exc:
        raise SystemExit(f"Error: {exc}") from exc


def json_stats(data):
    import json
    return json.dumps(data, indent=2, default=str)


if __name__ == "__main__":
    main()
