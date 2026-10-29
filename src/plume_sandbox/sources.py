"""Register of the documents behind every literature-derived value in this package.

Constants in ``plume_sandbox.data`` cite one of these IDs together with an exact table,
equation or page. REFERENCES.md is the human-readable copy of this register; a test checks
that the two stay in step.
"""

from dataclasses import dataclass

from .errors import UnverifiedSourceError


@dataclass(frozen=True)
class Source:
    id: str
    citation: str
    url: str
    accessed: str  # ISO date on which the document was read for this project
    notes: str = ""


_SOURCES = (
    Source(
        id="LNHB-I131",
        citation=(
            "LNE-LNHB/CEA, Table de Radionucléides: I-131 (DDEP recommended data). "
            "Evaluators V. Chisté, M. M. Bé; dated 13/11/2001 - 20/1/2014."
        ),
        url="http://www.lnhb.fr/nuclides/I-131_tables.pdf",
        accessed="2026-10-28",
    ),
    Source(
        id="LNHB-CS137",
        citation=(
            "LNE-LNHB/CEA, Table de Radionucléides: Cs-137 (DDEP recommended data). "
            "Evaluator S. Leblond; dated 02/12/2021 - 18/07/2023. The table asks to be cited as "
            "X. Mougeot et al., Metrologia 62 (2025) 029002, doi:10.1088/1681-7575/adb9de."
        ),
        url="http://www.lnhb.fr/nuclides/Cs-137_tables.pdf",
        accessed="2026-10-28",
    ),
    Source(
        id="BIPM-5-V4",
        citation=(
            "M.-M. Bé, V. Chisté, C. Dulieu, E. Browne, V. Chechev, N. Kuzmenko, F. Kondev, "
            "A. Luca, M. Galán, A. Pearce, X. Huang, Table of Radionuclides (Vol. 4 - A = 133 "
            "to 252), Monographie BIPM-5, BIPM, Sèvres, 2008. ISBN 92-822-2230-6."
        ),
        url=(
            "https://www.bipm.org/documents/20126/53814638/Monographie+BIPM-5+-+Volume+4+"
            "%282008%29.pdf/8cc59fdf-b966-81d7-7ce0-1d4ca78af5c9"
        ),
        accessed="2026-10-28",
        notes=(
            "Used only for the unit convention of the LNHB/DDEP tables (definition of the year). "
            "Assumed to apply to the later web evaluations of I-131 and Cs-137, which do not "
            "restate it."
        ),
    ),
    Source(
        id="ICRP-119",
        citation=(
            "ICRP, 2012. Compendium of Dose Coefficients based on ICRP Publication 60. "
            "ICRP Publication 119. Ann. ICRP 41(Suppl.)."
        ),
        url=(
            "https://www.icrp.org/docs/p%20119%20jaicrp%2041(s)%20compendium%20of%20dose%20"
            "coefficients%20based%20on%20icrp%20publication%2060.pdf"
        ),
        accessed="2026-10-28",
        notes=(
            "Public values are those of ICRP Publication 72 with CD corrections. ICRP "
            "Publication 158 (2024) replaces the Publication 56 series for some elements, "
            "including iodine and caesium, but was not accessible (paywalled). The half-lives "
            "printed in Table G.1 (8.04 d, 30.0 y) are those used by ICRP, not the DDEP values "
            "used for transport here."
        ),
    ),
    Source(
        id="HANNA-1982",
        citation=(
            "S. R. Hanna, G. A. Briggs, R. P. Hosker, Jr., Handbook on Atmospheric Diffusion, "
            "DOE/TIC-11223 (DE82002045), Technical Information Center, U.S. Department of "
            "Energy, 1982. ISBN 0-87079-127-3. OSTI ID 5591108."
        ),
        url="https://www.osti.gov/biblio/5591108",
        accessed="2026-10-28",
        notes=(
            "Table 4.5 reproduces the formulas recommended by Briggs (1973), ATDL Contribution "
            "79, which could not be located. Coefficients were read from a rendered image of "
            "the scanned page because the OCR text layer is unreliable."
        ),
    ),
    Source(
        id="ISC3-V2-1999",
        citation=(
            "U.S. EPA, User's Guide for the Industrial Source Complex (ISC3) Dispersion Models "
            "for use in the Multimedia, Multipathway and Multireceptor Risk Assessment (3MRA) "
            "for HWIR99, Volume II: Description of Model Algorithms. DRAFT, June 30, 1999. "
            "Prepared by Pacific Environmental Services, Contract 68-D7-0002."
        ),
        url="https://archive.epa.gov/epawaste/hazard/web/pdf/s0528.pdf",
        accessed="2026-10-28",
        notes=(
            "Draft edition; the final EPA-454/B-95-003b could not be retrieved. Used for the "
            "minimum wind speed, the near-source caution, and as a cross-check of the urban "
            "Briggs coefficients."
        ),
    ),
)

SOURCES: dict[str, Source] = {source.id: source for source in _SOURCES}


def get_source(source_id: str) -> Source:
    try:
        return SOURCES[source_id]
    except KeyError:
        raise UnverifiedSourceError(f"No registered source with ID {source_id!r}") from None
