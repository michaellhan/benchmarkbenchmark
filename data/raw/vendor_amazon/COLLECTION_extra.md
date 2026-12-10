## Amazon-specific notes

- Amazon publishes no open-weight Nova models on Hugging Face, so the only source is the technical
  report "The Amazon Nova Family of Models: Technical Report and Model Card" (arXiv:2506.12103,
  v1 submitted 2025-03-17; the models were announced 2024-12-03). `eval_date` is the arXiv v1 date.
- The report's tables are typeset with LaTeX `tabularray`. arXiv's HTML rendering splits their
  multi-line header cells across rows and shifts them by one column, so the generic table reader
  cannot line headers up with values. For Tables 1-8 the column meaning (benchmark, subset, metric,
  setting) is transcribed by hand in `pipeline/collect/vendor_open_fix.py` from the printed headers.
  Every number still comes from the HTML data rows. Per-model-group shot settings in Table 1 come from
  the settings row printed under each group.
- Footnote markers are stripped from values and kept in `notes`. Marker M means the competitor number
  was measured by Amazon; other letters are explained in each table's caption, which is quoted in
  the row's table context.
- Tables 9-10 (human win/tie/loss rates for Nova Canvas and Nova Reel) and Table 11 (definitions)
  are left out. The tokens/sec and BFCL latency columns are left out as non-benchmark measures.
- Meta rows for Nova Micro/Lite/Pro/Canvas are dated from the AWS announcement page
  (https://aws.amazon.com/about-aws/whats-new/2024/12/amazon-nova-foundation-models-bedrock/).
  Parameter counts are not disclosed.
