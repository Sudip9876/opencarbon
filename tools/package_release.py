"""Package the OpenCarbon pilot without local credentials or databases."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
FILES = [
    "README.md", "LICENSE", "requirements.txt", "Dockerfile", ".dockerignore",
    ".gitignore", ".streamlit/config.toml", "START-DEMO.bat",
    "dashboard/__init__.py", "dashboard/app.py", "dashboard/portal.py",
    "src/__init__.py", "src/carbon_calculator.py", "src/data_validation.py",
    "src/drive_storage.py", "src/exports.py", "src/inventory.py", "src/portal_store.py",
    "src/product_footprint.py", "src/scope1.py", "src/scope2.py", "src/scope3.py", "src/waste_accounting.py",
    "data/activity_data/company_activity_template.csv", "data/activity_data/sample_monthly_activity.csv",
    "data/emission_factors/demo_factors.csv", "data/sample_company_data/product_batches.csv",
    "data/sample_company_data/sample_waste.csv",
    "docs/assumptions.md", "docs/emission_factor_sources.md", "docs/google_drive_setup.md",
    "docs/limitations.md", "docs/methodology.md",
    "client-kit/INSTALLATION.md", "client-kit/DEPLOYMENT.md",
    "client-kit/SUPPORT-TERMS-DRAFT.md", "client-kit/SALES-PLAYBOOK.md", "client-kit/sales-page.html",
    "tests/test_calculations.py", "tests/test_drive_persistence.py", "tests/test_portal_store.py",
    "tests/test_factor_register.py", "tests/test_exports.py", "tools/package_release.py",
]


def main():
    output = ROOT / "release" / "OpenCarbon-Pilot.zip"
    for name in FILES:
        path = ROOT / name
        if path.is_symlink() or not path.is_file() or ROOT not in path.resolve().parents:
            raise ValueError(f"Missing or unsafe release file: {name}")
    output.parent.mkdir(exist_ok=True)
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        for name in FILES:
            archive.write(ROOT / name, "OpenCarbon-Pilot/" + name)
    print(output)


if __name__ == "__main__":
    main()
