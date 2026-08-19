import json
import os
from typing import List, Tuple
from PIL import Image
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import Show, Season, Episode, Artwork
from app.schemas import ValidationErrorItem, ValidationReportResponse

# Load reference config helper
def load_reference_config() -> dict:
    if os.path.exists(settings.REFERENCE_JSON_PATH):
        with open(settings.REFERENCE_JSON_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "sections": ["Featured", "Trending Now", "Popular on Peblo", "New Releases"],
        "categories": ["Kids", "Animation", "Documentary", "Drama", "Comedy", "Action"],
        "languages": ["en", "hi", "es", "fr"],
        "artwork": {
            "poster": {"aspect_ratio": "2:3", "width": 600, "height": 900, "max_size_kb": 200},
            "banner": {"aspect_ratio": "16:9", "width": 1280, "height": 720, "max_size_kb": 200},
            "thumbnail": {"aspect_ratio": "16:9", "width": 640, "height": 360, "max_size_kb": 200}
        }
    }

def check_image_specs(
    filepath: str, 
    art_type: str, 
    config: dict
) -> Tuple[bool, List[Tuple[str, str]]]:
    """
    Validates actual image file on disk.
    Returns (is_valid, errors_list_of_tuples) where tuples are (message, action).
    """
    errors = []
    art_specs = config.get("artwork", {}).get(art_type)
    if not art_specs:
        return True, []

    # 1. File size check (on disk)
    if not os.path.exists(filepath):
        # Fallback check relative to storage dir
        storage_file = os.path.join(settings.STORAGE_DIR, os.path.basename(filepath))
        if os.path.exists(storage_file):
            filepath = storage_file
        else:
            return False, [(f"Artwork file '{filepath}' does not exist on storage.", "Please upload the image file.")]

    file_size_bytes = os.path.getsize(filepath)
    file_size_kb = file_size_bytes / 1024.0
    max_kb = art_specs.get("max_size_kb", 200)
    
    if file_size_kb > max_kb:
        errors.append((
            f"{art_type.capitalize()} image file size ({file_size_kb:.1f} KB) exceeds the {max_kb} KB limit.",
            f"Please compress the image to be under {max_kb} KB and re-upload."
        ))

    # 2. Image dimensions & format check using Pillow
    try:
        with Image.open(filepath) as img:
            width, height = img.size
            img_format = img.format # JPEG, PNG, etc.
            
            if img_format not in ["JPEG", "PNG", "MPO"]: # MPO is sometimes returned for multi-picture JPEG
                errors.append((
                    f"Unsupported image format ({img_format}). Only JPEG and PNG are allowed.",
                    "Please export the image as JPEG or PNG and re-upload."
                ))

            # Aspect Ratio calculation
            expected_ar_str = art_specs.get("aspect_ratio", "16:9")
            try:
                num, den = map(float, expected_ar_str.split(":"))
                expected_ar = num / den
            except Exception:
                expected_ar = 16/9

            actual_ar = width / height
            
            # Allow minor aspect ratio tolerance (e.g. 5% variance)
            tolerance = 0.05
            if abs(actual_ar - expected_ar) > tolerance:
                # Calculate human-readable aspect ratio
                # For common aspect ratios we can output simplified values
                h_ar = f"{width}:{height}"
                if abs(actual_ar - 1.0) < 0.05:
                    h_ar = "1:1"
                elif abs(actual_ar - 1.33) < 0.05:
                    h_ar = "4:3"
                elif abs(actual_ar - 1.5) < 0.05:
                    h_ar = "3:2"
                elif abs(actual_ar - 0.67) < 0.05:
                    h_ar = "2:3"
                
                target_w = art_specs.get("width", 1280)
                target_h = art_specs.get("height", 720)
                errors.append((
                    f"{art_type.capitalize()} image must be approximately {expected_ar_str}. The uploaded image is {h_ar} ({width}x{height}).",
                    f"Please crop or resize the image around {target_w}x{target_h}."
                ))
    except Exception as e:
        errors.append((
            f"Failed to parse image file: {str(e)}",
            "Please ensure the file is a valid image and not corrupted."
        ))

    return len(errors) == 0, errors

def validate_all_data(db: Session) -> ValidationReportResponse:
    errors: List[ValidationErrorItem] = []
    config = load_reference_config()
    
    sections = config.get("sections", [])
    categories = config.get("categories", [])
    languages = config.get("languages", [])

    # 1. Show validations
    shows = db.query(Show).all()
    for show in shows:
        if show.status == "published":
            # Published show requires section
            if not show.section:
                errors.append(ValidationErrorItem(
                    entity="show",
                    entity_id=show.id,
                    field="section",
                    message=f"Show '{show.title}' is published but lacks a section assignment.",
                    action="Add a section (e.g., 'Trending Now', 'Featured') in the show editor."
                ))
            elif show.section not in sections:
                errors.append(ValidationErrorItem(
                    entity="show",
                    entity_id=show.id,
                    field="section",
                    message=f"Show '{show.title}' has invalid section '{show.section}'.",
                    action=f"Select one of the supported sections: {sections}."
                ))
            
            # Category validation
            if show.category and show.category not in categories:
                errors.append(ValidationErrorItem(
                    entity="show",
                    entity_id=show.id,
                    field="category",
                    message=f"Show '{show.title}' has invalid category '{show.category}'.",
                    action=f"Select one of the supported categories: {categories}."
                ))

        # Check nested seasons & episodes
        for season in show.seasons:
            if season.season_number < 0:
                errors.append(ValidationErrorItem(
                    entity="season",
                    entity_id=season.id,
                    field="season_number",
                    message=f"Season number {season.season_number} in show '{show.title}' is invalid.",
                    action="Season numbers must be greater than or equal to 0."
                ))
            
            for episode in season.episodes:
                # If either the show or the episode is marked as published, we enforce publication constraints
                is_publishing_required = (show.status == "published" or episode.status == "published")
                
                if is_publishing_required:
                    # Language check
                    if episode.language not in languages:
                        errors.append(ValidationErrorItem(
                            entity="episode",
                            entity_id=episode.id,
                            field="language",
                            message=f"Episode '{episode.title}' has unsupported language '{episode.language}'.",
                            action=f"Change language to one of: {languages}."
                        ))

                    # Duration check
                    if episode.duration is None or episode.duration <= 0:
                        errors.append(ValidationErrorItem(
                            entity="episode",
                            entity_id=episode.id,
                            field="duration",
                            message=f"Episode '{episode.title}' (ID {episode.id}) duration is required before publishing.",
                            action="Add the episode duration (in seconds) in the episode editor."
                        ))

                    # Artwork check
                    artworks = episode.artworks
                    if not artworks:
                        errors.append(ValidationErrorItem(
                            entity="episode",
                            entity_id=episode.id,
                            field="artworks",
                            message=f"Episode '{episode.title}' (ID {episode.id}) is published but has no artwork uploaded.",
                            action="Upload at least one valid image (Poster, Banner, or Thumbnail) for the episode."
                        ))
                    
                    # Validate individual artwork files
                    for art in artworks:
                        is_valid, art_errs = check_image_specs(art.filepath, art.type, config)
                        for msg, act in art_errs:
                            errors.append(ValidationErrorItem(
                                entity="artwork",
                                entity_id=art.id,
                                field="filepath",
                                message=msg,
                                action=act
                            ))
                            
    # Duplicate content_group + language check across database
    # Let's group all episodes by (content_group, language) and see if any have counts > 1
    # Note: DB constraint catches this on insert, but we double-check here.
    duplicates = (
        db.query(Episode.content_group, Episode.language)
        .group_by(Episode.content_group, Episode.language)
        .having(func.count(Episode.id) > 1)
        .all()
    )
    
    for cg, lang in duplicates:
        # Get affected episodes
        dup_eps = db.query(Episode).filter(Episode.content_group == cg, Episode.language == lang).all()
        for ep in dup_eps:
            errors.append(ValidationErrorItem(
                entity="episode",
                entity_id=ep.id,
                field="content_group",
                message=f"Episode '{ep.title}' has duplicate content group '{cg}' and language '{lang}' combination.",
                action="Modify the language or content group of this episode to be unique."
            ))

    return ValidationReportResponse(
        can_publish=len(errors) == 0,
        errors=errors
    )
