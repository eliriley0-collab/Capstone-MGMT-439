# Locked Changed-Input procedure

**Single proposed input.** Products gross margin is 36.8% of Products revenue in `notebook_inputs` in [apple_inputs.py](../apple_inputs.py). Enter 35.0 percentage units at the runner. This is a modeled product-cost sensitivity and has no status as Apple guidance. The application reads the same DCF and stress modules in both passes. The original scenario-specific overrides, approved scenario set, benchmark, portfolio target, source dates, and experimental limits remain fixed.

1. Publish the audited application baseline to your own course GitHub repository and note its commit. Keep `.env` and restricted vendor files local.
2. Close AI tools. Copy [the blank template](locked-prediction-template.md) to `docs/locked-prediction.md`. Write your prediction yourself, with the precise input, timestamp, financial reasoning and predicted decision effect. Commit the completed file, push the commit to GitHub, and preserve the stable GitHub commit URL and timestamp *before* executing anything. Verify that the commit is visible to the instructional team as appropriate.
3. With AI still closed, from that checkout with the project's Python environment activated, run the following command manually. Substitute the exact full SHA of your published prediction commit. The runner reads a completed prediction from that commit, checks that it belongs to local history, and reports both cases. You verify remote publication before running. The runner does not contact GitHub or Purdue.

   ```sh
   python run_locked_handoff.py --prediction-commit YOUR_FULL_GITHUB_COMMIT_SHA --products-gross-margin-pct 35.0 > evidence/locked-handoff-run.json
   ```

4. With AI still closed, preserve the output and execution time. Record the actual corporate and portfolio effects, the committee decision, comparison to your prediction, and any explanation for a difference or unchanged decision. Link the pre-run commit and the executed output from the validation record. Preserve your original prediction commit.

The preparation did not run this command or create a prediction.
