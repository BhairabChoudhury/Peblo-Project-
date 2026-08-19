import datetime
import json
import os
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Show, Season, Episode, Artwork, PublishRun
from app.validation import validate_all_data

def compile_catalogue(db: Session) -> dict:
    """
    Compiles the database shows, seasons, and episodes into a viewer-ready dictionary.
    Includes only published and valid content, groups by section, orders deterministically,
    and collapses language variants of episodes.
    """
    # 1. Query only published shows, ordered by title
    published_shows = (
        db.query(Show)
        .filter(Show.status == "published")
        .order_on_db = False # we'll sort in memory for consistency
    )
    
    shows_list = published_shows.all()
    # Sort in memory for deterministic ordering
    shows_list.sort(key=lambda s: s.title)

    catalogue = {
        "published_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "sections": {}
    }

    for show in shows_list:
        if not show.section:
            continue # skip shows without section (should have been caught by validation, but safeguard)
            
        show_data = {
            "id": show.id,
            "title": show.title,
            "synopsis": show.synopsis,
            "category": show.category,
            "seasons": [],
            "trailers": [] # Season 0 episodes are collected here instead of normal seasons
        }

        # Filter and sort seasons
        seasons = [s for s in show.seasons]
        seasons.sort(key=lambda s: s.season_number)

        for season in seasons:
            # Group episodes in this season
            episodes = [ep for ep in season.episodes if ep.status == "published"]
            
            # Collapse language variants sharing the same content_group
            collapsed_eps = {}
            for ep in episodes:
                cg = ep.content_group
                if cg not in collapsed_eps:
                    collapsed_eps[cg] = []
                collapsed_eps[cg].append(ep)
                
            # Convert collapsed episodes to viewer format
            viewer_episodes = []
            for cg, variants in collapsed_eps.items():
                # Sort variants by language code to be deterministic (e.g. 'en', 'hi')
                variants.sort(key=lambda v: v.language)
                
                # Use the first variant as primary metadata source
                primary = variants[0]
                languages = [v.language for v in variants]
                
                # Merge artworks from all variants
                artworks_map = {}
                for var in variants:
                    for art in var.artworks:
                        # If artwork type is not yet set, set it. Primary variant takes precedence.
                        if art.type not in artworks_map:
                            artworks_map[art.type] = art.filepath

                ep_data = {
                    "title": primary.title,
                    "episode_number": primary.episode_number,
                    "content_group": cg,
                    "languages": languages,
                    "duration": primary.duration,
                    "artworks": artworks_map
                }
                viewer_episodes.append(ep_data)

            # Sort episodes by episode_number
            viewer_episodes.sort(key=lambda e: e["episode_number"])

            if season.season_number == 0:
                # Season 0 is trailers - save to show trailers field
                show_data["trailers"].extend(viewer_episodes)
            else:
                # Normal season
                season_data = {
                    "season_number": season.season_number,
                    "title": season.title,
                    "episodes": viewer_episodes
                }
                show_data["seasons"].append(season_data)

        # Only add show to section if it has seasons or trailers
        if show_data["seasons"] or show_data["trailers"]:
            section_name = show.section
            if section_name not in catalogue["sections"]:
                catalogue["sections"][section_name] = []
            catalogue["sections"][section_name].append(show_data)

    # Sort each section's list of shows by title
    for section_name in catalogue["sections"]:
        catalogue["sections"][section_name].sort(key=lambda x: x["title"])

    return catalogue

def publish_catalogue(db: Session, user_id: int) -> Tuple[bool, str]:
    """
    Validates, compiles, and writes the catalogue atomically.
    Returns (success, message).
    """
    # 1. Run validation
    report = validate_all_data(db)
    if not report.can_publish:
        err_msg = f"Failed to publish. {len(report.errors)} blocking validation error(s) present."
        # Record failed run
        run = PublishRun(
            published_by_id=user_id,
            status="failed",
            error_message=err_msg
        )
        db.add(run)
        db.commit()
        return False, err_msg

    try:
        # 2. Compile catalogue
        catalogue_data = compile_catalogue(db)

        # 3. Atomic replacement
        target_path = os.path.join(settings.STORAGE_DIR, "catalogue.json")
        temp_path = os.path.join(settings.STORAGE_DIR, "catalogue.json.tmp")
        
        # Ensure directories exist
        os.makedirs(settings.STORAGE_DIR, exist_ok=True)

        # Write to temp file
        with open(temp_path, "w", encoding="utf-8") as f:
            json.dump(catalogue_data, f, indent=2)
            f.flush()
            os.fsync(f.fileno()) # ensure written to disk

        # Atomic replace
        os.replace(temp_path, target_path)

        # Record successful run
        run = PublishRun(
            published_by_id=user_id,
            status="success",
            error_message=None
        )
        db.add(run)
        db.commit()

        return True, "Catalogue published successfully."

    except Exception as e:
        err_msg = f"Failed during compilation or write: {str(e)}"
        run = PublishRun(
            published_by_id=user_id,
            status="failed",
            error_message=err_msg
        )
        db.add(run)
        db.commit()
        return False, err_msg
