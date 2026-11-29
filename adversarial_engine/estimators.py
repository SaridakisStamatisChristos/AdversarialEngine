"""Exact robust location estimators for bounded offline measurements."""
from fractions import Fraction
from .robust import _sample, _median


def _trim_count(n: int, trim: int) -> None:
    if type(trim) is not int or trim < 0 or 2 * trim >= n:
        raise ValueError("trim must leave at least one observation")


def trimmed_mean(values, trim: int) -> Fraction:
    """Discard exactly trim observations from each sorted tail."""
    xs = sorted(_sample(values))
    n = len(xs)
    _trim_count(n, trim)
    return sum(xs[trim:n-trim], Fraction(0)) / (n-2*trim)


def winsorized_mean(values, trim: int) -> Fraction:
    """Replace each tail by its nearest retained order statistic."""
    xs = sorted(_sample(values))
    n = len(xs)
    _trim_count(n, trim)
    return (sum(xs[trim:n-trim], Fraction(0)) +
            trim*(xs[trim]+xs[n-trim-1])) / n


def block_means(values, blocks: int) -> tuple[Fraction, ...]:
    """Use consecutive balanced nonempty blocks; earliest blocks get remainders.

    The caller must establish meaningful independent sampling blocks.
    No random partition, block selection, or population assumption is implied.
    """
    xs = _sample(values)
    n = len(xs)
    if type(blocks) is not int or not 1 <= blocks <= n:
        raise ValueError("invalid block count")
    q, r = divmod(n, blocks)
    result = []
    pos = 0
    for i in range(blocks):
        size = q + int(i < r)
        result.append(sum(xs[pos:pos+size], Fraction(0))/size)
        pos += size
    return tuple(result)


def median_of_means(values, blocks: int) -> Fraction:
    return _median(sorted(block_means(values, blocks)))
