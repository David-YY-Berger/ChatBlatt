from abc import ABC
from dataclasses import dataclass
from functools import total_ordering
import logging
import re
from typing import Any
from urllib.parse import quote

from backend.db.data_names.Books import Book
from backend.models_db.Enums import SourceType
from backend.models_db.SourceClasses.SectionSorting import get_section_sort_key

logger = logging.getLogger(__name__)

""" must be init w key"""
@total_ordering
@dataclass
class SourceClass(ABC):
    # example key: BT_Bava Batra_0_13b:9-14a:4 , or TN_Joshua_0_2:1–24
    key: str # (src_type:SourceType _ book:str _ chapter:int _ section:str)

    def __init__(self, key:str):
        self.key = key

    ################################################## Sorting ############################################

    # Canonical source-type ordering: TN first, then MS, then BT, then everything else
    _SOURCE_TYPE_ORDER = {"TN": 0, "MS": 1, "BT": 2}

    def sort_key(self):
        """Return a tuple used for canonical ordering:
        (source_type_priority, book.order, section_sort_key)
        Source type priority: TN=0, MS=1, BT=2, everything else=3.
        """
        book = self.get_book_from_key(self.key)
        book_order = book.order if book else 0
        src_type_name = self.key[:2] if self.key else ""
        src_type_priority = self._SOURCE_TYPE_ORDER.get(src_type_name, 3)
        section = self.get_section_from_key(self.key) if self.key else ""
        return src_type_priority, book_order, get_section_sort_key(src_type_name, section)

    def __eq__(self, other):
        if not isinstance(other, SourceClass):
            return NotImplemented
        return self.key == other.key

    def __lt__(self, other):
        if not isinstance(other, SourceClass):
            return NotImplemented
        return self.sort_key() < other.sort_key()

    def __hash__(self):
        return hash(self.key)

    ################################################## Getters ############################################

    def get_key(self) -> str:
        return self.key

    def get_src_type(self) -> SourceType | str | None:
        if self.key:
            return self.get_src_type_from_key(self.key)
        else:
            return None

    def get_book(self):
        """Returns the Book object for this source, or None if not found."""
        if self.key:
            return self.get_book_from_key(self.key)
        else:
            return None

    def get_book_name(self) -> str:
        """Returns the book's database_name string."""
        book = self.get_book()
        return book.database_name if book else ""

    def get_chapter(self) -> int:
        if self.key:
            return self.get_chapter_from_key(self.key)
        else:
            return 0

    def get_chapter_str(self) -> str:
        return "" if self.get_chapter() == 0 else str(self.get_chapter())

    def get_parasha(self) -> str:
        parts = self.key.split("_")
        if len(parts) != 4:
            raise ValueError(f"Invalid source key: {self.key!r}")
        from backend.db.data_names.Parashot import validate_parasha_component
        component = parts[2]
        if component.isdigit():
            return "0"
        validate_parasha_component(component)
        return component

    def get_section(self) -> str:
        if self.key:
            return self.get_section_from_key(self.key)
        else:
            return ""

    def get_sefaria_url(self) -> str | None:
        """Return a Sefaria reader URL for a supported source reference."""
        parts = self.key.split("_")
        book = self.get_book()
        if len(parts) != 4 or not book or book.source_type != self.get_src_type():
            logger.warning("Cannot construct Sefaria URL for source key %r", self.key)
            return None
        section = parts[3].strip().replace("–", "-").replace("—", "-")
        if book.source_type == SourceType.TN:
            pattern = r"\d+(?::\d+)?(?:-\d+(?::\d+)?)?"
        elif book.source_type == SourceType.BT:
            pattern = r"\d+[ab](?::\d+)?(?:-(?:\d+[ab]:)?\d+|-\d+[ab])?"
        elif book.source_type in (SourceType.MS, SourceType.JT, SourceType.MD):
            pattern = r"\d+(?::\d+)+"
        else:
            return None
        if not re.fullmatch(pattern, section):
            logger.warning("Cannot construct Sefaria URL for source key %r", self.key)
            return None
        ref = f"{book.database_name.replace(' ', '_')}.{section.replace(':', '.')}"
        return f"https://www.sefaria.org/{quote(ref, safe='._-')}"


    ################################################## to_ methods ############################################

    def to_dict(self) -> dict[str, Any]:
        """Convert the Source object to a dictionary"""
        book = self.get_book()
        return {
            "src_type": str(self.get_src_type()),  # stringify enum
            "book": book.database_name if book else "",
            "chapter": self.get_chapter(),
            "parasha": self.get_parasha(),
            "section": self.get_section(),
        }

    def __str__(self) -> str:
        """English human-readable representation: e.g. 'Bava Batra 13b:9-14a:4' or 'Joshua 2:1–24'"""
        book = self.get_book()
        book_name = book.en_display_name if book else self.get_book_name()
        section = self.get_section()
        chapter = self.get_chapter()
        location = section if section else (str(chapter) if chapter else "")
        category = f" ({book.category.value})" if book and book.category else ""
        return f"{book_name}{category} {location}".strip()

    def to_heb_str(self) -> str:
        """Hebrew human-readable representation: e.g. 'בבא בתרא יג:ט' or 'יהושע ב:א'"""
        book = self.get_book()
        book_name = book.heb_display_name if book else self.get_book_name()
        section = self.get_section()
        chapter = self.get_chapter()
        location = section if section else (str(chapter) if chapter else "")
        category = f" ({book.category.hebrew})" if book and book.category else ""
        return f"{book_name}{category} {location}".strip()

    ################################################## misc ############################################

    def is_valid_else_get_error_list(self) -> list[str]:
        """Validate the Source object and return a list of error messages if invalid"""
        errors = []

        if not self.get_book_name().strip():
            errors.append("Book is null or empty!")

        if not isinstance(self.get_chapter(), int) or self.get_chapter() < 0:
            errors.append("Chapter must be a non-negative integer!")

        if not self.get_section().strip():
            errors.append("Section is null or empty!")

        return errors

    @staticmethod
    def get_collection_name_from_key(key: str) -> str:
        src_type = SourceClass.get_src_type_from_key(key)
        if src_type:
            return src_type.name
        else:
            return ""

    @staticmethod
    def get_src_type_from_key(key: str) -> SourceType | None:
        prefix = key[:2]
        return SourceType[prefix] if prefix in SourceType.__members__ else None

    @staticmethod
    def get_book_from_key(key) -> Book | None:
        """Return the Book object corresponding to the book name in the key.
        Falls back to None if the book is not found in the registry.
        """
        from backend.db.data_names.Books import Books
        parts = key.split("_")
        if len(parts) < 2:
            return None
        db_name = parts[1]
        return Books.get_by_db_name(db_name)

    @staticmethod
    def get_book_name_from_key(key) -> str:
        """Convenience: return just the book database_name string from a key."""
        parts = key.split("_")
        if len(parts) < 2:
            return ""
        return parts[1]

    @staticmethod
    def get_chapter_from_key(key) -> int:
        parts = key.split("_")
        if len(parts) < 3:
            return 0
        if parts[2].isdigit():
            return int(parts[2])
        from backend.db.data_names.Parashot import validate_parasha_component
        validate_parasha_component(parts[2])
        return 0

    @staticmethod
    def get_section_from_key(key) -> str:
        parts = key.split("_")
        if len(parts) < 4:
            return ""
        else:
            return parts[3]

    @staticmethod
    def get_key_from_details(src_type: SourceType, book: str, chapter: int, section: str) -> str:
        if not src_type:
            raise ValueError("src_type must be specified")

        book = book or "no book"
        chapter = chapter or "0"
        section = section or "no section"

        return f"{src_type.name}_{book}_{chapter}_{section}"

    @staticmethod
    def get_key_from_parasha_details(src_type: SourceType, book: str, parasha: str, section: str) -> str:
        from backend.db.data_names.Parashot import validate_parasha_component
        validate_parasha_component(parasha)
        if not src_type or not book or not section or "_" in book or "_" in section:
            raise ValueError("Invalid source key components")
        return f"{src_type.name}_{book}_{parasha}_{section}"