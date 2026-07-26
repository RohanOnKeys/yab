"""
Internal engine powering YAB's public API and CLI.

Nothing in `yab.core` is meant to be imported directly by end users —
it's re-exported, where relevant, through the top-level `yab` package
and through `yab.cli`. The pieces, in the order a call to
`yab.use()`/`yab.write()` passes through them:

    caller_resolver   Figures out which file/notebook cell called
                       `yab.write()`, so it knows where to inject.
    template_registry Looks up a template by name and reports which
                       abstraction levels (full/partial/raw) it supports.
    renderer           Renders a template's Jinja source with the
                       caller's parameters into raw Python source.
    formatter          Runs Black and Ruff over that source so
                       generated code reads like hand-written code.
    abstraction        Executes "full"/"partial"/"raw" source and wraps
                       the result for `yab.use()` to return.
    injector           Writes/updates the formatted source inside a
                       target `.py` file or `.ipynb` notebook cell for
                       `yab.write()`.
"""