"""NumPy spatial helpers and an optional compiled infection-transition kernel."""

import numpy as np

try:
    from numba import vectorize

    @vectorize(["boolean(float64, float64, float64)"], nopython=True)
    def stochastic_infection(contact_probability, contact_draw, infectious):
        """Return whether this contact infected a susceptible person."""
        return infectious > 0.5 and contact_draw < contact_probability

    NUMBA_AVAILABLE = True
except ImportError:
    NUMBA_AVAILABLE = False

    def stochastic_infection(contact_probability, contact_draw, infectious):
        return (np.asarray(infectious) > 0.5) & (contact_draw < contact_probability)


def pairwise_distances(points, other_points=None):
    """Broadcast coordinates into a distance matrix (no Python pair loops)."""
    points = np.asarray(points, dtype=np.float64)
    other_points = points if other_points is None else np.asarray(other_points, dtype=np.float64)
    differences = points[:, None, :] - other_points[None, :, :]
    return np.sqrt(np.sum(differences * differences, axis=2))


def grid_hashes(points, cell_width):
    """Map each (x, y) position to an integer grid-cell key."""
    if cell_width <= 0:
        raise ValueError("cell_width must be positive")
    cells = np.floor(np.asarray(points) / cell_width).astype(np.int64)
    return cells[:, 0] * 1_000_003 + cells[:, 1]


def nearby_pairs(points, cell_width):
    """Return index pairs in the same spatial cell using sorted grid hashes."""
    keys = grid_hashes(points, cell_width)
    order = np.argsort(keys)
    sorted_keys = keys[order]
    boundaries = np.r_[0, np.flatnonzero(np.diff(sorted_keys)) + 1, len(order)]
    pairs = []
    for start, stop in zip(boundaries[:-1], boundaries[1:]):
        members = order[start:stop]
        if len(members) > 1:
            pairs.extend((int(members[0]), int(other)) for other in members[1:])
    return pairs


def parallel_contact_counts(points, infectious_mask, radius):
    """Count nearby infectious neighbors; Numba parallel kernel when available."""
    points = np.asarray(points, dtype=np.float64)
    infectious_mask = np.asarray(infectious_mask, dtype=np.bool_)
    try:
        from numba import njit, prange

        @njit(parallel=True)
        def count_kernel(xy, infectious, max_radius):
            counts = np.zeros(len(xy), dtype=np.int64)
            radius_squared = max_radius * max_radius
            for person in prange(len(xy)):
                total = 0
                for other in range(len(xy)):
                    if person != other and infectious[other]:
                        dx = xy[person, 0] - xy[other, 0]
                        dy = xy[person, 1] - xy[other, 1]
                        if dx * dx + dy * dy <= radius_squared:
                            total += 1
                counts[person] = total
            return counts

        return count_kernel(points, infectious_mask, radius)
    except ImportError:
        distances = pairwise_distances(points)
        return ((distances <= radius) & infectious_mask[None, :]).sum(axis=1)
