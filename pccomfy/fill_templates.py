"""The Prompt Templates of Fill Selection (user 16.12.: "eine Convenience Library für typische Editing-Prozesse"): ready
sentences per button ("Add something new", "Edit what's there"), with and without a reference image; without Tk.

Every sentence names the picture as image 1 and a reference image as image 2 (user 15.12.: both images); the window writes
the names in the model's form. A word in capitals is for the user to replace. Nothing here was run on the GPU yet.
"""

from __future__ import annotations

import re

WITHOUT_REF, WITH_REF = "Without reference image", "With reference image"
MARKS = (
    "NEW OBJECT",
    "NEW GARMENT",
    "OBJECT",
    "THING",
    "SURFACE",
    "PERSON",
    "ANIMAL",
    "ACCESSORY",
    "COLOUR",
    "MATERIAL",
    "GARMENT",
    "HAIRSTYLE",
    "TEXT",
)
_MARK = re.compile(r"\b(?:" + "|".join(MARKS) + r")\b")

# way ("add" / "edit", gui_modes.FILL_WAY_ADD / _EDIT) -> group -> (name, sentence)
TEMPLATES = {
    "add": {
        WITHOUT_REF: (
            ("Add object", "Add OBJECT to image 1."),
            ("Add next to something", "Add OBJECT next to the THING in image 1."),
            ("Add on a surface", "Add OBJECT on the SURFACE in image 1."),
            ("Add on the wall", "Hang OBJECT on the wall in image 1."),
            ("Add person", "Add PERSON standing in image 1."),
            ("Add animal", "Add ANIMAL sitting on the SURFACE in image 1."),
            ("Add accessory", "Give the person in image 1 ACCESSORY."),
            ("Add in the background", "Add THING in the background of image 1."),
            ("Add sign with text", "Add a sign with the words “TEXT” to image 1."),
        ),
        WITH_REF: (
            ("Add object from image 2", "Add the OBJECT from image 2 to image 1."),
            ("Place next to something", "Place the OBJECT from image 2 next to the THING in image 1."),
            ("Place on a surface", "Place the OBJECT from image 2 on the SURFACE in image 1."),
            ("Add person from image 2", "Add the person from image 2 to image 1."),
            ("Add accessory from image 2", "Give the person in image 1 the ACCESSORY from image 2."),
            ("Put logo on object", "Put the logo from image 2 on the OBJECT in image 1."),
            ("Hang picture on the wall", "Hang the picture from image 2 on the wall in image 1."),
        ),
    },
    "edit": {
        WITHOUT_REF: (
            ("Replace object", "Replace the OBJECT in image 1 with NEW OBJECT."),
            ("Change colour", "Make the OBJECT in image 1 COLOUR."),
            ("Change material", "Make the OBJECT in image 1 out of MATERIAL."),
            ("Change clothing", "Change the GARMENT of the person in image 1 to NEW GARMENT."),
            ("Change hairstyle", "Change the hair of the person in image 1 to HAIRSTYLE."),
            ("Make person smile", "Make the person in image 1 smile."),
            ("Open object", "Open the OBJECT in image 1."),
            ("Make it look new", "Make the OBJECT in image 1 look new and clean."),
            ("Change sign text", "Change the text on the sign in image 1 to “TEXT”."),
            ("Replace sky", "Replace the sky in image 1 with a sunset sky."),
        ),
        WITH_REF: (
            ("Replace object", "Replace the OBJECT in image 1 with the OBJECT from image 2."),
            ("Apply pattern", "Give the OBJECT in image 1 the pattern of image 2."),
            ("Copy colour", "Give the OBJECT in image 1 the colour of the OBJECT in image 2."),
            ("Change clothing", "Dress the person in image 1 in the GARMENT from image 2."),
            ("Change hairstyle", "Give the person in image 1 the hairstyle of the person in image 2."),
            ("Replace sky", "Replace the sky in image 1 with the sky from image 2."),
            ("Replace label", "Replace the label on the OBJECT in image 1 with the logo from image 2."),
        ),
    },
}


def groups(way: str, with_ref: bool, tag_style: str = "") -> list[dict]:
    """The picker's groups for one button: lines of text, not picture tiles ("rows"); the group with a reference image only
    for a model that takes one."""
    from . import refslots

    return [
        {
            "name": name,
            "rows": True,
            "styles": [{"name": n, "text": refslots.to_style(t, tag_style)} for n, t in entries],
        }
        for name, entries in TEMPLATES[way].items()
        if with_ref or name != WITH_REF
    ]


def first_mark(text: str) -> tuple[int, int] | None:
    """(start, end) of the first word in capitals the user has to replace, None without one."""
    m = _MARK.search(text)
    return m.span() if m else None
