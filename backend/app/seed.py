import json
import os
import sys

# Add parent directory to system path to import app modules
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.config import settings
from app.database import SessionLocal
from app.auth import get_password_hash
from app.models import User, Show, Season, Episode, Artwork

def seed_database():
    db = SessionLocal()
    try:
        print("Starting database seeding...")

        # 1. Seed Users if not present
        admin = db.query(User).filter(User.email == "admin@peblo.tv").first()
        if not admin:
            admin = User(
                email="admin@peblo.tv",
                hashed_password=get_password_hash("password123"),
                role="admin"
            )
            db.add(admin)
            print("Seeded User: admin@peblo.tv (role=admin)")

        editor = db.query(User).filter(User.email == "editor@peblo.tv").first()
        if not editor:
            editor = User(
                email="editor@peblo.tv",
                hashed_password=get_password_hash("password123"),
                role="editor"
            )
            db.add(editor)
            print("Seeded User: editor@peblo.tv (role=editor)")

        db.commit()

        # 2. Seed Shows
        if not os.path.exists(settings.SEED_SHOWS_PATH):
            print(f"Seed file not found at {settings.SEED_SHOWS_PATH}. Skipping shows seeding.")
            return

        with open(settings.SEED_SHOWS_PATH, "r", encoding="utf-8") as f:
            shows_data = json.load(f)

        # Clear existing shows, seasons, episodes, artworks to start clean
        # Cascades are active in database model, so deleting shows deletes all children
        db.query(Show).delete()
        print("Cleared existing shows from database.")

        for s_data in shows_data:
            show = Show(
                title=s_data["title"],
                synopsis=s_data.get("synopsis", ""),
                section=s_data.get("section"),
                category=s_data.get("category"),
                status=s_data.get("status", "draft")
            )
            db.add(show)
            db.flush() # get show.id
            print(f"Seeding Show: {show.title}")

            for se_data in s_data.get("seasons", []):
                season = Season(
                    show_id=show.id,
                    season_number=se_data["season_number"],
                    title=se_data.get("title", f"Season {se_data['season_number']}")
                )
                db.add(season)
                db.flush() # get season.id

                for ep_data in se_data.get("episodes", []):
                    episode = Episode(
                        season_id=season.id,
                        title=ep_data["title"],
                        episode_number=ep_data["episode_number"],
                        content_group=ep_data["content_group"],
                        language=ep_data["language"],
                        duration=ep_data.get("duration"),
                        status=ep_data.get("status", "draft")
                    )
                    db.add(episode)
                    db.flush() # get episode.id

                    for art_data in ep_data.get("artworks", []):
                        # Calculate or specify default resolution
                        width = 640 if art_data["type"] == "thumbnail" else 600
                        height = 360 if art_data["type"] == "thumbnail" else 900
                        if art_data["type"] == "banner":
                            width, height = 1280, 720
                            
                        # If size testing applies, check physical file
                        size_kb = 100.0
                        full_path = os.path.join(settings.STORAGE_DIR, os.path.basename(art_data["filepath"]))
                        if os.path.exists(full_path):
                            size_kb = os.path.getsize(full_path) / 1024.0
                            try:
                                from PIL import Image
                                with Image.open(full_path) as img:
                                    width, height = img.size
                            except Exception:
                                pass

                        artwork = Artwork(
                            episode_id=episode.id,
                            type=art_data["type"],
                            filepath=art_data["filepath"],
                            width=width,
                            height=height,
                            file_size_kb=size_kb
                        )
                        db.add(artwork)

        db.commit()
        print("Database seeding completed successfully!")
    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {str(e)}")
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
