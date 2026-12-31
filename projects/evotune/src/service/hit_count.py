"""Hit count check for the protein representation stage.

jax_unirep folds the training set with KFold(n_splits=...), and the thread keeps
one hit back as the validation set, so a training set smaller than n_splits makes
scikit-learn raise a message no user can act on. Checking it first lets the stage
fail with a readable reason instead.
"""

VALIDATION_SET_HITS = 1


def hitCountError(nSplits: int | None, hitCount: int, trainSetSize: int) -> str:
    """Return the reason the stage cannot run, or an empty string when it can."""
    if nSplits is None or nSplits < 2:
        return ""
    if trainSetSize >= nSplits:
        return ""

    required = nSplits + VALIDATION_SET_HITS
    return (
        f"The protein representation stage needs at least {required} selected hits "
        f"because n_splits is {nSplits} and {VALIDATION_SET_HITS} hit is kept as the "
        f"validation set, but {hitCount} were sent, which leaves a training set of "
        f"{trainSetSize}. Select more hits, widen the query filters, or lower n_splits."
    )
