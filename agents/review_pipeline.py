import json
from pathlib import Path

from agents.approval_agent import ApprovalAgent
from agents.bug_hunter import BugHunter
from agents.code_reviewer import AICodeReviewer
from agents.developer_agent import DeveloperAgent
from agents.finding_verifier import FindingVerifier
from agents.fix_validator import FixValidator
from agents.logical_bug_detector import LogicalBugDetector
from agents.regression_tester import RegressionTester
from agents.safe_file_applier import SafeFileApplier
from agents.static_analyzer import StaticAnalyzer
from core.repository_scanner import RepositoryScanner
from core.test_context_analyzer import TestContextAnalyzer

ROOT_DIR = Path(__file__).resolve().parent.parent


class DevProofReviewPipeline:

    def __init__(self):

        self.reviewer = AICodeReviewer()
        self.verifier = FindingVerifier()
        self.static_analyzer = StaticAnalyzer()
        self.bug_hunter = BugHunter()
        self.logical_bug_detector = LogicalBugDetector()
        self.developer = DeveloperAgent()
        self.test_context_analyzer = TestContextAnalyzer()
        self.fix_validator = FixValidator()
        self.regression_tester = RegressionTester()
        self.approval_agent = ApprovalAgent()
        self.safe_file_applier = SafeFileApplier()

        self.scanner = RepositoryScanner

    def run(self, repository_path):

        repository = Path(repository_path).resolve()

        print("\n[1/12] Scanning repository...")

        if not repository.exists() or not repository.is_dir():
            print("Invalid repository path!")
            return

        scanner = self.scanner(repository)
        scan_report = scanner.scan_repository()

        python_files = [
            file
            for file in scan_report["files"]
            if Path(file).suffix.lower() == ".py"
        ]

        print("Repository:", scan_report["repository"])
        print("Total source files:", scan_report["total_files"])
        print("Python files to review:", len(python_files))

        if not python_files:
            print("No Python files found.")
            return

        # -----------------------------------
        # BASELINE REGRESSION TESTING
        # -----------------------------------

        print("\nRunning baseline regression tests...")

        baseline_report = self.regression_tester.run_tests(
            repository
        )

        print("Baseline status:", baseline_report["status"])

        file_reports = []

        # -----------------------------------
        # FILE-BY-FILE REVIEW
        # -----------------------------------

        for index, file_path in enumerate(python_files, start=1):

            path = Path(file_path)

            relative_path = str(
                path.resolve().relative_to(repository)
            )

            print(
                f"\n[{index}/{len(python_files)}] "
                f"Reviewing: {relative_path}"
            )

            # STEP 0: CAPTURE ORIGINAL SOURCE

            print("  Capturing original source snapshot...")

            try:
                original_code_snapshot = path.read_text(
                    encoding="utf-8"
                )

            except (OSError, UnicodeDecodeError) as error:
                original_code_snapshot = None
                snapshot_error = str(error)

            else:
                snapshot_error = None

            # STEP 1: AI CODE REVIEW

            print("  Running AI code review...")

            try:
                ai_report = self.reviewer.review_file(file_path)

            except Exception as error:  # noqa: BLE001
                ai_report = f"AI REVIEW ERROR: {error}"

            # STEP 2: FINDING VERIFICATION

            print("  Verifying AI findings...")

            try:
                verification_report = self.verifier.verify_file(
                    file_path,
                    ai_report
                )

            except Exception as error:  # noqa: BLE001
                verification_report = {
                    "status": "ERROR",
                    "message": str(error),
                    "findings": [],
                    "verified_findings": 0
                }

            # STEP 3: RUFF STATIC ANALYSIS

            print("  Running Ruff analysis...")

            try:
                static_report = self.static_analyzer.analyze_file(
                    file_path
                )

            except Exception as error:  # noqa: BLE001
                static_report = {
                    "file": path.name,
                    "error": str(error),
                    "issues": [],
                    "total_issues": 0
                }

            # STEP 4: BUGHUNTER

            print("  Running BugHunter...")

            try:
                bug_report = self.bug_hunter.analyze_file(
                    file_path
                )

            except Exception as error:  # noqa: BLE001
                bug_report = {
                    "status": "ERROR",
                    "message": str(error),
                    "findings": [],
                    "total_findings": 0
                }

            # STEP 5: LOGICAL BUG DETECTOR

            print("  Detecting logical bugs...")

            try:
                logical_report = (
                    self.logical_bug_detector.analyze_file(
                        file_path
                    )
                )

            except Exception as error:  # noqa: BLE001
                logical_report = {
                    "status": "ERROR",
                    "message": str(error),
                    "findings": [],
                    "total_findings": 0
                }

            # STEP 6: PREPARE DEVELOPER ISSUES

            print("  Preparing developer issues...")

            developer_issues = []

            developer_issues.extend(
                bug_report.get("findings", [])
            )

            developer_issues.extend(
                logical_report.get("findings", [])
            )

            developer_issues.extend(
                static_report.get("issues", [])
            )

            verified_findings = [
                finding
                for finding in verification_report.get("findings", [])
                if finding.get("status")
                == "REFERENCE_AND_CODE_VERIFIED"
            ]

            developer_issues.extend(verified_findings)

            # STEP 7: EXTRACT RELATED TEST CONTEXT

            print("  Extracting related test context...")

            try:
                test_context = (
                    self.test_context_analyzer.extract_test_context(
                        repository,
                        file_path
                    )
                )

            except Exception as error:  # noqa: BLE001
                test_context = []

                print(
                    "  Test context extraction failed:",
                    error
                )

            print(
                "  Related test cases found:",
                len(test_context)
            )

            # STEP 8: DEVELOPER AGENT

            print("  Generating proposed fixes...")

            if developer_issues:

                try:
                    developer_report = self.developer.propose_fix(
                        file_path,
                        developer_issues,
                        test_context=test_context
                    )

                except Exception as error:  # noqa: BLE001
                    developer_report = {
                        "status": "ERROR",
                        "message": str(error),
                        "source_modified": False
                    }

            else:

                developer_report = {
                    "status": "SKIPPED",
                    "message": "No issues detected.",
                    "source_modified": False
                }

            # STEP 9: FIX VALIDATOR

            print("  Validating proposed fix...")

            if developer_report.get("status") == "PROPOSAL_GENERATED":

                try:
                    validation_report = self.fix_validator.validate_fix(
                        file_path,
                        developer_report
                    )

                except Exception as error:  # noqa: BLE001
                    validation_report = {
                        "status": "ERROR",
                        "message": str(error),
                        "original_modified": False
                    }

            else:

                validation_report = {
                    "status": "SKIPPED",
                    "message": "No proposed fix available.",
                    "original_modified": False
                }

            # STEP 10: TARGETED REGRESSION TESTING

            print("  Running targeted regression tests...")

            if (
                validation_report.get("status") == "VALIDATION_PASSED"
                and test_context
            ):

                try:
                    targeted_report = (
                        self.regression_tester.run_targeted_tests(
                            repository,
                            relative_path,
                            validation_report["corrected_code"],
                            test_context
                        )
                    )

                except Exception as error:  # noqa: BLE001
                    targeted_report = {
                        "status": "ERROR",
                        "passed": False,
                        "message": str(error)
                    }

            elif validation_report.get("status") == "VALIDATION_PASSED":

                targeted_report = {
                    "status": "SKIPPED",
                    "passed": None,
                    "message": "No related test cases found."
                }

            else:

                targeted_report = {
                    "status": "SKIPPED",
                    "passed": None,
                    "message": "Fix validation did not pass."
                }

            print(
                "  Targeted regression status:",
                targeted_report["status"]
            )

            # STEP 11: FULL REGRESSION TESTING

            print("  Running full regression tests...")

            if (
                validation_report.get("status") == "VALIDATION_PASSED"
                and targeted_report.get("status") in {
                    "PASSED",
                    "SKIPPED"
                }
            ):

                try:
                    regression_updated = (
                        self.regression_tester.run_updated_tests(
                            repository,
                            relative_path,
                            validation_report["corrected_code"]
                        )
                    )

                    regression_report = (
                        self.regression_tester.compare_results(
                            baseline_report,
                            regression_updated
                        )
                    )

                except Exception as error:  # noqa: BLE001
                    regression_report = {
                        "status": "ERROR",
                        "message": str(error)
                    }

            else:

                regression_report = {
                    "status": "SKIPPED",
                    "message": (
                        "Targeted regression testing failed "
                        "or fix validation did not pass."
                    )
                }

            # STEP 12: HASH-BASED HUMAN APPROVAL

            print("  Checking human approval requirements...")

            if (
                validation_report.get("status") == "VALIDATION_PASSED"
                and targeted_report.get("status") in {
                    "PASSED",
                    "SKIPPED"
                }
                and regression_report.get("status") == "PASSED"
                and original_code_snapshot is not None
            ):

                try:
                    approval_report = (
                        self.approval_agent.request_approval(
                            relative_path,
                            validation_report,
                            regression_report,
                            original_code_snapshot
                        )
                    )

                except Exception as error:  # noqa: BLE001
                    approval_report = {
                        "status": "ERROR",
                        "approved": False,
                        "message": str(error)
                    }

            else:

                approval_message = (
                    "Validation or regression testing did not pass."
                )

                if targeted_report.get("status") == "FAILED":
                    approval_message = (
                        "Targeted regression tests failed."
                    )

                if targeted_report.get("status") == "ERROR":
                    approval_message = (
                        "Targeted regression testing encountered an error."
                    )

                if snapshot_error:
                    approval_message = (
                        "Unable to capture original source: "
                        + snapshot_error
                    )

                approval_report = {
                    "status": "SKIPPED",
                    "approved": False,
                    "message": approval_message
                }

            # STEP 13: SAFE FILE APPLICATION

            print("  Checking safe file application...")

            if (
                approval_report.get("status") == "APPROVED"
                and approval_report.get("approved") is True
            ):

                try:
                    safe_application_report = (
                        self.safe_file_applier.apply_fix(
                            original_file=file_path,
                            validation_report=validation_report,
                            regression_report=regression_report,
                            approval_report=approval_report,
                            expected_original_code=original_code_snapshot
                        )
                    )

                except Exception as error:  # noqa: BLE001
                    safe_application_report = {
                        "status": "ERROR",
                        "message": str(error),
                        "file_modified": False
                    }

            else:

                safe_application_report = {
                    "status": "SKIPPED",
                    "message": "Human approval was not granted.",
                    "file_modified": False
                }

            print(
                "  Safe application status:",
                safe_application_report.get("status")
            )

            # STEP 14: SAVE FILE REPORT

            file_reports.append({
                "file": relative_path,
                "ai_review": ai_report,
                "verification": verification_report,
                "static_analysis": static_report,
                "bug_hunter": bug_report,
                "logical_bug_detection": logical_report,
                "test_context": test_context,
                "developer": developer_report,
                "fix_validation": validation_report,
                "targeted_regression_testing": targeted_report,
                "regression_testing": regression_report,
                "human_approval": approval_report,
                "safe_file_application": safe_application_report
            })

        # -----------------------------------
        # REPOSITORY STATISTICS
        # -----------------------------------

        print("\nGenerating repository statistics...")

        total_ruff_issues = sum(
            report["static_analysis"].get("total_issues", 0)
            for report in file_reports
        )

        total_verified_findings = sum(
            report["verification"].get("verified_findings", 0)
            for report in file_reports
        )

        total_bug_findings = sum(
            report["bug_hunter"].get("total_findings", 0)
            for report in file_reports
        )

        total_logical_findings = sum(
            report["logical_bug_detection"].get(
                "total_findings", 0
            )
            for report in file_reports
        )

        # -----------------------------------
        # LOGICAL BUG CONFIDENCE STATISTICS
        # -----------------------------------

        logical_findings = [
            finding
            for report in file_reports
            for finding in report[
                "logical_bug_detection"
            ].get("findings", [])
            if isinstance(finding, dict)
        ]

        total_high_confidence = sum(
            finding.get("confidence") == "HIGH"
            for finding in logical_findings
        )

        total_medium_confidence = sum(
            finding.get("confidence") == "MEDIUM"
            for finding in logical_findings
        )

        total_low_confidence = sum(
            finding.get("confidence") == "LOW"
            for finding in logical_findings
        )

        # -----------------------------------
        # FIX STATISTICS
        # -----------------------------------

        total_developer_proposals = sum(
            report["developer"].get("status")
            == "PROPOSAL_GENERATED"
            for report in file_reports
        )

        total_validated_fixes = sum(
            report["fix_validation"].get("status")
            == "VALIDATION_PASSED"
            for report in file_reports
        )

        total_targeted_tests_passed = sum(
            report["targeted_regression_testing"].get("status")
            == "PASSED"
            for report in file_reports
        )

        total_targeted_tests_failed = sum(
            report["targeted_regression_testing"].get("status")
            == "FAILED"
            for report in file_reports
        )

        total_regression_passed = sum(
            report["regression_testing"].get("status")
            == "PASSED"
            for report in file_reports
        )

        total_regressions_detected = sum(
            report["regression_testing"].get("status")
            == "REGRESSION_DETECTED"
            for report in file_reports
        )

        total_approved_fixes = sum(
            report["human_approval"].get("approved", False)
            for report in file_reports
        )

        total_rejected_fixes = sum(
            report["human_approval"].get("status") == "REJECTED"
            for report in file_reports
        )

        total_applied_fixes = sum(
            report["safe_file_application"].get("status")
            == "FIX_APPLIED"
            for report in file_reports
        )

        total_application_failures = sum(
            report["safe_file_application"].get("status")
            == "ERROR"
            for report in file_reports
        )

        # -----------------------------------
        # TEST CONTEXT STATISTICS
        # -----------------------------------

        total_test_contexts = sum(
            len(report.get("test_context", []))
            for report in file_reports
        )

        # -----------------------------------
        # FINAL REPORT
        # -----------------------------------

        final_report = {
            "repository": scan_report["repository"],
            "repository_path": str(repository),
            "total_source_files": scan_report["total_files"],
            "languages": scan_report["languages"],
            "python_files_reviewed": len(file_reports),
            "baseline_test_status": baseline_report["status"],
            "total_verified_findings": total_verified_findings,
            "total_ruff_issues": total_ruff_issues,
            "total_bug_hunter_findings": total_bug_findings,
            "total_logical_bug_findings": total_logical_findings,
            "high_confidence_findings": total_high_confidence,
            "medium_confidence_findings": total_medium_confidence,
            "low_confidence_findings": total_low_confidence,
            "total_test_contexts": total_test_contexts,
            "total_developer_proposals": total_developer_proposals,
            "total_validated_fixes": total_validated_fixes,
            "targeted_tests_passed": total_targeted_tests_passed,
            "targeted_tests_failed": total_targeted_tests_failed,
            "regression_tests_passed": total_regression_passed,
            "regressions_detected": total_regressions_detected,
            "total_approved_fixes": total_approved_fixes,
            "total_rejected_fixes": total_rejected_fixes,
            "total_applied_fixes": total_applied_fixes,
            "total_application_failures": total_application_failures,
            "file_reports": file_reports
        }

        # -----------------------------------
        # SAVE REPORT
        # -----------------------------------

        output_dir = ROOT_DIR / "results"
        output_dir.mkdir(exist_ok=True)

        report_path = (
            output_dir / "repository_review_report.json"
        )

        with open(
            report_path,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                final_report,
                file,
                indent=4
            )

        # -----------------------------------
        # FINAL SUMMARY
        # -----------------------------------

        print("\n===== DEVPROOF AI REPOSITORY REPORT =====")

        print("Repository:", scan_report["repository"])
        print("Source files:", scan_report["total_files"])
        print("Python files reviewed:", len(file_reports))
        print("Baseline tests:", baseline_report["status"])

        print("Verified AI findings:", total_verified_findings)
        print("Ruff issues:", total_ruff_issues)
        print("BugHunter findings:", total_bug_findings)
        print("Logical bug findings:", total_logical_findings)

        print("  HIGH confidence:", total_high_confidence)
        print("  MEDIUM confidence:", total_medium_confidence)
        print("  LOW confidence:", total_low_confidence)

        print("Related test contexts:", total_test_contexts)
        print("Developer proposals:", total_developer_proposals)
        print("Validated fixes:", total_validated_fixes)
        print("Targeted tests passed:", total_targeted_tests_passed)
        print("Targeted tests failed:", total_targeted_tests_failed)
        print("Regression tests passed:", total_regression_passed)
        print("Regressions detected:", total_regressions_detected)

        print("Human-approved fixes:", total_approved_fixes)
        print("Human-rejected fixes:", total_rejected_fixes)

        print("Successfully applied fixes:", total_applied_fixes)
        print("Application failures:", total_application_failures)

        print("\nReport saved:")
        print(report_path)


if __name__ == "__main__":

    pipeline = DevProofReviewPipeline()
    pipeline.run(ROOT_DIR)