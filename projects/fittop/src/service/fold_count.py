"""Fold count check for the top model stage.

doRidgeRegression folds each training batch with KFold(n_splits=min(10, len(X))),
and len(X) is the smaller of the training batch size and the lab result, so a
single sample gives n_splits=1 and scikit-learn raises a message no user can act
on. Checking it first lets the stage fail with a readable reason instead.
"""

MIN_FOLDS = 2


def foldCountError(labResultCount: int, trainBatchSizes) -> str:
    """Return the reason the stage cannot run, or an empty string when it can."""
    if labResultCount < MIN_FOLDS:
        return (
            f"The top model stage needs at least {MIN_FOLDS} lab sequences because "
            f"RidgeCV cross-validates them, but {labResultCount} were sent. Add more "
            f"lab results before running the stage."
        )

    smallest = min(trainBatchSizes) if trainBatchSizes else 0
    if smallest < MIN_FOLDS:
        return (
            f"The top model stage needs every training batch size to be at least "
            f"{MIN_FOLDS} because RidgeCV cross-validates each batch, but the "
            f"smallest is {smallest}. Raise the training batch sizes before running "
            f"the stage."
        )

    return ""
