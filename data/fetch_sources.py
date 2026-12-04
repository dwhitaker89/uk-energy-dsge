"""Download the calibration sources into data/raw/<source>/ (run by `python cli.py fetch`).

Each file is checked against the SHA-256 of the vintage the model was calibrated on. A
different hash means the publisher has revised or replaced the file: the download is kept and
the script exits with an error naming the file. To accept the new vintage, run
`python cli.py build` and `python cli.py run`, check the calibration, then update the hash in
SOURCES and the Versions section of the source's manifest.md.

    python data/fetch_sources.py           # download missing files only
    python data/fetch_sources.py --force   # download everything again
"""

from __future__ import annotations

import argparse
import hashlib
import logging
import sys
import urllib.request
from dataclasses import dataclass
from pathlib import Path

RAW = Path(__file__).resolve().parent / "raw"
USER_AGENT = "climate-dsge/0.1 (data refresh)"
log = logging.getLogger("fetch")


@dataclass(frozen=True)
class Source:
    folder: str
    filename: str
    url: str
    sha256: str


SOURCES = (
    Source(
        "ons-etb-fye2024",
        "etbreferencetablesfye202324final.xlsx",
        "https://www.ons.gov.uk/file?uri=/peoplepopulationandcommunity/personalandhouseholdfinances/incomeandwealth/"
        "datasets/theeffectsoftaxesandbenefitsonhouseholdincomefinancialyearending2014/financialyearending2024/"
        "etbreferencetablesfye202324final.xlsx",
        "2e38c1694d922427509879b9553a4c3473b8ba1174898c2dd414668ecbb2bf73",
    ),
    Source(
        "ons-family-spending-fye2025",
        "workbook1detailedexpenditureandtrends.xlsx",
        "https://www.ons.gov.uk/file?uri=/peoplepopulationandcommunity/personalandhouseholdfinances/expenditure/"
        "datasets/familyspendingworkbook1detailedexpenditureandtrends/fye2025/workbook1detailedexpenditureandtrends.xlsx",
        "af8d4a4464c0cc0a49195495a6e665667234379ac08293037a69e065d8931076",
    ),
    Source(
        "desnz-dukes-2026",
        "DUKES_4.1.1.xlsx",
        "https://assets.publishing.service.gov.uk/media/6a69f47e701b2d693e5b9420/DUKES_4.1.1.xlsx",
        "65e4c5d42186eeb75fa181c8ff91427d6b524a9816530e8d8d5645f3d921b880",
    ),
    Source(
        "desnz-dukes-2026",
        "DUKES_3.1.1.xlsx",
        "https://assets.publishing.service.gov.uk/media/6a69f0c74dda8076771a4340/DUKES_3.1.1.xlsx",
        "bfbf0f8c59e9c9e4847d622a427d4f7702b22c115ff85966f88b4cdba9acf8d2",
    ),
    Source(
        "desnz-dukes-2026",
        "DUKES_5.6.xlsx",
        "https://assets.publishing.service.gov.uk/media/6a6a3616862aaf18d9c629eb/DUKES_5.6.xlsx",
        "1335dce766c36a3fa4a27be2ad951292b994877998839a9fdb21670957d30d64",
    ),
    Source(
        "desnz-quarterly-energy-prices",
        "table_321.xlsx",
        "https://assets.publishing.service.gov.uk/media/6ab54240734e2435f202f060/table_321.xlsx",
        "b58d7dc9dcb3313876b77f31af59a1e2b218b7872211550602fe024b5d57740c",
    ),
    Source(
        "ons-supply-use-tables-2026",
        "supublicationtablesbb26.xlsx",
        "https://www.ons.gov.uk/file?uri=/economy/nationalaccounts/supplyandusetables/datasets/"
        "inputoutputsupplyandusetables/current/supublicationtablesbb26.xlsx",
        "716c9e023e95cad60d3ca6affb058540887f436ad21a2f3c0f8f01eec0bbeaa8",
    ),
    Source(
        "ons-capital-stocks-2025",
        "capitalstockstables2025.xlsx",
        "https://www.ons.gov.uk/file?uri=/economy/nationalaccounts/uksectoraccounts/datasets/"
        "capitalstocksconsumptionoffixedcapital/current/capitalstockstables2025.xlsx",
        "71a995c315b016a507532bb16fd454494b3d4f4fce34fdeedd8beb25c9120de7",
    ),
    Source(
        "ons-dfdk",
        "dfdk_bb.csv",
        "https://www.ons.gov.uk/generator?format=csv&uri=/economy/grossdomesticproductgdp/timeseries/dfdk/bb",
        "f96704aba579c39c7871d77bcb2e79009c19b6eeab5b67e4ffb8f1488f5ad8ef",
    ),
    Source(
        "ons-sap-gas-2026",
        "systemaveragepriceofgasdataset261126.xlsx",
        "https://www.ons.gov.uk/file?uri=/economy/economicoutputandproductivity/output/datasets/"
        "systemaveragepricesapofgas/2026/systemaveragepriceofgasdataset261126.xlsx",
        "301fdf63335ba6e96fe5bc37991561c5bcff7ae9f1bd78962e31ba9eff1d0912",
    ),
    Source(
        "ons-mm23-2026",
        "mm23.csv",
        "https://www.ons.gov.uk/file?uri=/economy/inflationandpriceindices/datasets/consumerpriceindices/current/mm23.csv",
        "e7530d25cc10716c515e58a549724eb8f1d1ed08725b8da5cd57fbede6f65c1f",
    ),
    Source(
        "ofgem-cap-2026",
        "default-tariff-cap-level.xlsx",
        "https://www.ofgem.gov.uk/sites/default/files/2026-11/default-tariff-cap-level.xlsx",
        "77987f19d73edc98c3f78620e0780e38c1e7d63fe507cdc6b3a20ad450f037c7",
    ),
    Source(
        "obr-efo-oct-2026",
        "october-2026-efo-detailed-forecast-tables-receipts.xlsx",
        "https://obr.uk/download/october-2026-economic-and-fiscal-outlook-detailed-forecast-tables-receipts/?tmstv=1795835458",
        "d115705716d77b11c190385d41cb1924f30080c9331a8a386c04d4e65a368e95",
    ),
    Source(
        "eurostat-eii-2026",
        "sts_inpr_q_C.json",
        "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/sts_inpr_q?format=JSON&nace_r2=C&s_adj=SCA&unit=I21&indic_bt=PRD&sinceTimePeriod=2019-Q1",
        "bf211f6c8ca9d4545803a583d8089a3d2d8bfaf352c6b1bed058e8bba27a7a73",
    ),
    Source(
        "eurostat-eii-2026",
        "sts_inpr_q_C17.json",
        "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/sts_inpr_q?format=JSON&nace_r2=C17&s_adj=SCA&unit=I21&indic_bt=PRD&sinceTimePeriod=2019-Q1",
        "66e7e1e70c2af26d540583a4a5b76df18c9de3c2069ebf7bf118dd792a94ad5b",
    ),
    Source(
        "eurostat-eii-2026",
        "sts_inpr_q_C20.json",
        "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/sts_inpr_q?format=JSON&nace_r2=C20&s_adj=SCA&unit=I21&indic_bt=PRD&sinceTimePeriod=2019-Q1",
        "05c52baf018590ce1c9074c9f9ece035477d3515d78acc19d0d488cc03df9c9d",
    ),
    Source(
        "eurostat-eii-2026",
        "sts_inpr_q_C22.json",
        "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/sts_inpr_q?format=JSON&nace_r2=C22&s_adj=SCA&unit=I21&indic_bt=PRD&sinceTimePeriod=2019-Q1",
        "f3f82f0d7c12f173b9057c1d1211abee004e6100e47a5cab58d9cfcd6af787c8",
    ),
    Source(
        "eurostat-eii-2026",
        "sts_inpr_q_C23.json",
        "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/sts_inpr_q?format=JSON&nace_r2=C23&s_adj=SCA&unit=I21&indic_bt=PRD&sinceTimePeriod=2019-Q1",
        "ffea9289f8dfab59365dc62c12463b826182355e68e39eb7c3cf0657771834bd",
    ),
    Source(
        "eurostat-eii-2026",
        "sts_inpr_q_C24.json",
        "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/sts_inpr_q?format=JSON&nace_r2=C24&s_adj=SCA&unit=I21&indic_bt=PRD&sinceTimePeriod=2019-Q1",
        "f06a10e17251785f584fd944a72f3b4c9bc619fa67510d5709ffc07558763f19",
    ),
    Source(
        "eurostat-eii-2026",
        "nrg_pc_203_gas.json",
        "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nrg_pc_203?format=JSON&nrg_cons=GJ100000-999999&tax=X_TAX&currency=EUR&unit=KWH&sinceTimePeriod=2019-S1",
        "7b51a2f67cc5ed7f9da161c9fec72fd7119f79aabd6231aa8773a8f7e510e9fc",
    ),
    Source(
        "eurostat-eii-2026",
        "nrg_pc_205_electricity.json",
        "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nrg_pc_205?format=JSON&nrg_cons=MWH20000-69999&tax=X_TAX&currency=EUR&unit=KWH&sinceTimePeriod=2019-S1",
        "9d5405341fdd81ad65939d2a7ea3a56f29ef9c8deff47b4cbf83177bd3685e91",
    ),
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def download(source: Source, force: bool) -> bool:
    """Download one file (unless present and unchanged). Return True if it matches the calibrated vintage."""
    target = RAW / source.folder / source.filename
    if target.exists() and not force and sha256(target) == source.sha256:
        log.info("%s: present, matches the calibrated vintage", target.relative_to(RAW))
        return True
    target.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(source.url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=120) as response:
        data = response.read()
    partial = target.with_suffix(target.suffix + ".part")
    partial.write_bytes(data)
    partial.replace(target)
    if sha256(target) == source.sha256:
        log.info("%s: downloaded (%s bytes), matches the calibrated vintage", target.relative_to(RAW), f"{len(data):,}")
        return True
    log.error("%s: downloaded, but differs from the vintage the model was calibrated on", target.relative_to(RAW))
    return False


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--force", action="store_true", help="download every file again")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    changed = [s.filename for s in SOURCES if not download(s, args.force)]
    if changed:
        sys.exit(
            f"New vintage of {', '.join(changed)}: the publisher has revised or replaced it. Run "
            "`python cli.py build` and `python cli.py run`, check models/calibration/outputs/results.json, "
            "then update the hash in data/fetch_sources.py and the source's manifest.md to accept it."
        )


if __name__ == "__main__":
    main()
