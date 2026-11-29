#!/bin/bash
# Render the evaluation quality-gate markdown report (quality-gate-report.md).
# Reads PASS_RATE, QUALITY_GATE_PASSED, STATUS, GRADED_TESTS, UNGRADED_TESTS,
# ERROR_REASON, RUN_RESULT, FAIL_THRESHOLD, EVALUATION_SUITE from the
# environment; writes overall_status/report_created
# to $GITHUB_OUTPUT.

set -euo pipefail

GRADED_TESTS="${GRADED_TESTS:-0}"
UNGRADED_TESTS="${UNGRADED_TESTS:-0}"
ERROR_REASON="${ERROR_REASON:-}"
# Ungraded evals (the grader's reply wasn't valid JSON) are left out of the rate
PASS_RATE_LINE="${PASS_RATE}%"
if [ "$GRADED_TESTS" != "0" ]; then
  PASS_RATE_LINE="${PASS_RATE}% of ${GRADED_TESTS} graded evals"
  if [ "$UNGRADED_TESTS" != "0" ]; then
    PASS_RATE_LINE="${PASS_RATE_LINE} (${UNGRADED_TESTS} ungraded and excluded; reasons in the Run MCP Evaluations job summary)"
  fi
fi

echo "Creating quality gate report..."

if [ "$STATUS" = "skipped" ]; then
  OVERALL_STATUS="⏭️ SKIPPED"
  GATE_EMOJI="⚪"
elif [ "$RUN_RESULT" = "success" ] && [ "$QUALITY_GATE_PASSED" = "true" ]; then
  OVERALL_STATUS="✅ PASSED"
  GATE_EMOJI="🟢"
elif [ "$RUN_RESULT" = "success" ] && [ "$QUALITY_GATE_PASSED" = "false" ]; then
  OVERALL_STATUS="⚠️ PASSED (Below Threshold)"
  GATE_EMOJI="🟡"
else
  OVERALL_STATUS="❌ FAILED"
  GATE_EMOJI="🔴"
fi

cat > quality-gate-report.md << EOF
# ${GATE_EMOJI} Evaluation Quality Gate Report

## Overall Result: ${OVERALL_STATUS}

**Pass Rate**: ${PASS_RATE_LINE}
**Threshold**: ${FAIL_THRESHOLD}%
**Evaluation Suite**: ${EVALUATION_SUITE}
**Quality Gate**: ${QUALITY_GATE_PASSED}

## Assessment

EOF

case "$STATUS" in
  skipped)
    if [ -n "$ERROR_REASON" ]; then
      {
        echo "⏭️ **Skipped** - ${ERROR_REASON}."
        echo ""
        echo "The \`OPENAI_API_KEY\` secret is set but was not accepted. Replace it, or delete it to skip the evaluations quietly."
      } >> quality-gate-report.md
    else
      {
        echo "⏭️ **Skipped** - \`OPENAI_API_KEY\` is not available to this run."
        echo ""
        echo "Dependabot and fork PRs can't read repository secrets. Dispatch the workflow to evaluate this change."
      } >> quality-gate-report.md
    fi
    ;;
  error)
    {
      echo "❌ **Evaluations produced no usable result.**"
      echo ""
      if [ -n "$ERROR_REASON" ]; then
        echo "Reason: ${ERROR_REASON}"
      else
        echo "The run stopped before its results were parsed (e.g. the step timed out)."
      fi
      echo ""
      echo "See the Run MCP Evaluations job log and summary."
    } >> quality-gate-report.md
    ;;
  success)
    {
      echo "🎉 **Excellent!** All evaluations passed successfully."
      echo ""
      echo "The code changes maintain high quality standards and functionality."
    } >> quality-gate-report.md
    ;;
  good)
    {
      echo "✅ **Good!** Evaluations passed with high success rate."
      echo ""
      echo "The code changes meet quality standards with minor issues."
    } >> quality-gate-report.md
    ;;
  acceptable)
    {
      echo "⚠️ **Acceptable** but could be improved."
      echo ""
      echo "The code changes meet minimum quality requirements."
      echo "Consider reviewing failed tests and improving implementation."
    } >> quality-gate-report.md
    ;;
  poor)
    {
      echo "🔴 **Poor performance** - significant issues detected."
      echo ""
      echo "The code changes have quality issues that should be addressed."
      echo "Review failed evaluations and improve implementation before merging."
    } >> quality-gate-report.md
    ;;
  *)
    {
      echo "❓ **Unknown status** - evaluation results unclear."
      echo ""
      echo "Please review the evaluation logs for more information."
    } >> quality-gate-report.md
    ;;
esac

{
  echo ""
  echo "## Recommendations"
  echo ""
} >> quality-gate-report.md

if [ "$STATUS" = "skipped" ]; then
  {
    echo "- ▶️ **Run it manually**: dispatch *Evaluation Quality Gate* from the Actions tab"
  } >> quality-gate-report.md
elif [ "$QUALITY_GATE_PASSED" = "false" ]; then
  {
    echo "- 🔍 **Review failed evaluations** in the uploaded artifacts"
    echo "- 🛠️ **Fix failing test scenarios** to improve pass rate"
    echo "- 📋 **Update implementation** based on evaluation feedback"
    echo "- ✅ **Re-run evaluations** after making improvements"
  } >> quality-gate-report.md
else
  {
    echo "- ✅ **Quality gate passed** - no immediate action required"
    echo "- 📊 **Monitor evaluation trends** over time"
    echo "- 🎯 **Consider running comprehensive evaluations** for important changes"
  } >> quality-gate-report.md
fi

{
  echo ""
  echo "---"
  echo "*Quality gate is currently non-blocking. This assessment is for informational purposes.*"
  echo ""
  echo "📁 **Evaluation artifacts**: Check the Actions tab for detailed results"
} >> quality-gate-report.md

echo "overall_status=${OVERALL_STATUS}" >> "$GITHUB_OUTPUT"
echo "report_created=true" >> "$GITHUB_OUTPUT"

cat quality-gate-report.md
