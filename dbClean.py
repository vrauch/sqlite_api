# cleanup_db.py
from sqlalchemy import text
from db import SessionLocal  # your existing module

def clean_master28_names():
    """
    Clean Domain and Sub-Domain columns in Master28:
    - Trim leading/trailing whitespace
    - Remove leading '-', '_' and spaces
    - Normalize basic non-printable chars while keeping \n
    - Capitalize first letter, lower the rest
    """

    with SessionLocal() as db:
        # 1) Trim and strip leading '-', '_' and spaces for Domain
        db.execute(text("""
            UPDATE Master28
            SET Domain =
                TRIM(
                    LTRIM(
                        REPLACE(REPLACE(Domain, X'0D', ''), X'00', ''),
                        '- _'
                    )
                )
            WHERE Domain IS NOT NULL;
        """))

        # 2) Trim and strip leading '-', '_' and spaces for "Sub-Domain"
        db.execute(text("""
            UPDATE Master28
            SET "Sub-Domain" =
                TRIM(
                    LTRIM(
                        REPLACE(REPLACE("Sub-Domain", X'0D', ''), X'00', ''),
                        '- _'
                    )
                )
            WHERE "Sub-Domain" IS NOT NULL;
        """))

        # 3) Capitalize first char, lower rest for Domain
        db.execute(text("""
            UPDATE Master28
            SET Domain =
                CASE
                    WHEN Domain IS NULL OR Domain = '' THEN Domain
                    ELSE
                        UPPER(SUBSTR(Domain, 1, 1)) ||
                        LOWER(SUBSTR(Domain, 2))
                END;
        """))

        # 4) Capitalize first char, lower rest for "Sub-Domain"
        db.execute(text("""
            UPDATE Master28
            SET "Sub-Domain" =
                CASE
                    WHEN "Sub-Domain" IS NULL OR "Sub-Domain" = '' THEN "Sub-Domain"
                    ELSE
                        UPPER(SUBSTR("Sub-Domain", 1, 1)) ||
                        LOWER(SUBSTR("Sub-Domain", 2))
                END;
        """))

        db.commit()


def clean_subdomain_descriptions():
    """
    Clean sd_description in SubDomain:
    - Trim leading/trailing whitespace
    - Remove leading '-', '_' and spaces
    - Strip some non-printable chars but keep line breaks
    - Sentence-case: first char upper, rest lower
    """

    with SessionLocal() as db:
        # 1) Trim + remove leading '-', '_' and spaces + basic non-printables
        db.execute(text("""
            UPDATE SubDomain
            SET sd_description =
                TRIM(
                    LTRIM(
                        REPLACE(REPLACE(sd_description, X'0D', ''), X'00', ''),
                        '- _'
                    )
                )
            WHERE sd_description IS NOT NULL;
        """))

        # 2) Sentence-case: first char upper, rest lower
        db.execute(text("""
            UPDATE SubDomain
            SET sd_description =
                CASE
                    WHEN sd_description IS NULL OR sd_description = '' THEN sd_description
                    ELSE
                        UPPER(SUBSTR(sd_description, 1, 1)) ||
                        LOWER(SUBSTR(sd_description, 2))
                END;
        """))

        db.commit()
