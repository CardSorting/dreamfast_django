#!/usr/bin/env python3
"""
Enhanced linting script for DreamFast Django project.
Runs all improved linting tools with comprehensive analysis.
"""

from pathlib import Path
import subprocess
import sys


def run_command(cmd, description, show_output=False):
    """Run a command and return success status."""
    print(f"\n🔍 {description}")
    print(f"Running: {' '.join(cmd)}")

    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True, cwd=Path(__file__).parent
        )
        if result.returncode == 0:
            print("✅ Success")
            if show_output and result.stdout:
                print(
                    "Output:",
                    (
                        result.stdout[:500] + "..."
                        if len(result.stdout) > 500
                        else result.stdout
                    ),
                )
            return True
        else:
            print("❌ Failed")
            if result.stdout:
                print(
                    "STDOUT:",
                    (
                        result.stdout[:300] + "..."
                        if len(result.stdout) > 300
                        else result.stdout
                    ),
                )
            if result.stderr:
                print(
                    "STDERR:",
                    (
                        result.stderr[:300] + "..."
                        if len(result.stderr) > 300
                        else result.stderr
                    ),
                )
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def main():
    """Run all enhanced linting tools."""
    print("🚀 Starting Enhanced DreamFast Django Linting")
    print("=" * 60)

    # Enhanced linting commands with improved configurations
    commands = [
        (
            ["python", "-m", "black", "--check", "--diff", "."],
            "Black code formatting (88 chars, preview mode)",
        ),
        (
            ["python", "-m", "isort", "--check-only", "--diff", "."],
            "isort import sorting (Google style)",
        ),
        (
            ["python", "-m", "flake8", ".", "--max-complexity=12"],
            "Flake8 style checking (enhanced rules)",
        ),
        (
            [
                "python",
                "-m",
                "pylint",
                "api",
                "diffusion",
                "models",
                "processing",
                "--score=no",
            ],
            "Pylint analysis (Django-aware)",
        ),
        (
            [
                "python",
                "-m",
                "mypy",
                ".",
                "--ignore-missing-imports",
                "--show-error-codes",
            ],
            "MyPy type checking (enhanced)",
        ),
    ]

    results = []
    for cmd, description in commands:
        success = run_command(cmd, description, show_output=True)
        results.append((description, success))

    # Summary with detailed analysis
    print("\n" + "=" * 60)
    print("📊 ENHANCED LINTING SUMMARY")
    print("=" * 60)

    passed = 0
    for description, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {description}")
        if success:
            passed += 1

    print(f"\n📈 Results: {passed}/{len(results)} tools passed")

    # Configuration summary
    print("\n🔧 Enhanced Configuration Features:")
    print("• Black: 88-char lines, preview mode, comprehensive exclusions")
    print("• isort: Google style, Django-aware, trailing commas")
    print("• Flake8: Complexity 12, Google docstrings, enhanced rules")
    print("• Pylint: Django plugin, balanced analysis, similarity detection")
    print("• MyPy: Enhanced output, comprehensive module overrides")

    if passed == len(results):
        print("\n🎉 All enhanced linting checks passed!")
        return 0
    else:
        print(
            f"\n⚠️  {len(results) - passed} linting checks failed. Review output above."
        )
        print(
            "💡 Run 'python -m black .' and 'python -m isort .' to auto-fix formatting"
            " issues."
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())
