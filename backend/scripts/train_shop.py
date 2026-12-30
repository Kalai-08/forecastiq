import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.database import SessionLocal, engine
from app.services.training import MODEL_DIR, train_shop

def main() -> None:
    parser = argparse.ArgumentParser(description="Train models for every product of one shop")
    parser.add_argument("--shop-id", type=int, required=True)  # compulsary
    args = parser.parse_args()
    print("database: ", engine.url.render_as_string(hide_password=True))  # display db url 
    print("models in: ", MODEL_DIR.resolve())  # display models actual path 

    # Training
    with SessionLocal() as db:  # db session is automatically close when the with block is finished
        summaries = train_shop(db, args.shop_id)
        if not summaries:
            print("No sales found for this shop id")
            return 
        print(f"\n{'product':<10}{'status':<9}{'ver':>4}{'MAE':>8}{'naive':>8}{'skill':>8} active")  # <10 : 10 characters width,left aligned , >8 : 8 characters width right aligned 

        for s in summaries:
            if s.status == "trained":
                print(f"{s.product:<10}{s.status:<9}{s.version:>4}{s.mae:>8.2f}{s.baseline_mae:>8.2f}{s.skill:>8.2f}  {'yes' if s.is_active else 'no'}")
            else:
                print(f"{s.product:<10}{s.status:<9} {s.reason}")

# Execute main function
if __name__ == "__main__":
    main()