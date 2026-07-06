import subprocess
import os
import sys

def main():
    print("Starting End-to-End Pipeline Verification...")
    
    # Run pytest with coverage against the app services layer specifically.
    # Exclude models since we want to cover the business logic.
    cmd = [
        "python", "-m", "pytest",
        "tests/backend/e2e",
        "--cov=app.api",
        "--cov=app.services",
        "--cov-report=json:coverage.json",
        "--cov-report=term",
        "-v"
    ]
    env = os.environ.copy()
    env["DATABASE_URL"] = "sqlite+aiosqlite:///./test_e2e.db"
    
    result = subprocess.run(cmd, capture_output=True, text=True, env=env)
    
    # Generate the Markdown report
    report_path = "e2e_report.md"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("# E2E Test Execution Report\n\n")
        
        if result.returncode == 0:
            f.write("## 🟢 Status: PASSED\n")
            f.write("All End-to-End workflow verifications passed successfully.\n\n")
        else:
            f.write("## 🔴 Status: FAILED\n")
            f.write("Some End-to-End workflow verifications failed.\n\n")
            
        f.write("## Pytest Output\n")
        f.write("```text\n")
        f.write(result.stdout)
        if result.stderr:
            f.write("\n" + result.stderr)
        f.write("\n```\n")
        
    print(result.stdout)
    if result.stderr:
        print(result.stderr, file=sys.stderr)
        
    print(f"\nReport generated at {report_path}")
    sys.exit(result.returncode)

if __name__ == "__main__":
    main()
