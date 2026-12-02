"""Structured NumPy records and appendable HDF5 snapshots for Unit IV."""

import numpy as np

STATE_DTYPE = np.dtype([("id", "i8"), ("x", "f8"), ("y", "f8"),
                        ("state", "i1"), ("days", "i2")])


def to_structured(snapshot):
    records = np.empty(len(snapshot), dtype=STATE_DTYPE)
    for field in STATE_DTYPE.names:
        records[field] = snapshot[field].to_numpy()
    return records


def append_hdf5_snapshots(snapshots, path):
    """Stream each day to a resizable HDF5 dataset with gzip compression."""
    try:
        import h5py
    except ImportError as error:
        raise RuntimeError("Install h5py from requirements.txt to save HDF5") from error
    if not snapshots:
        return
    dtype = np.dtype([(field, STATE_DTYPE.fields[field][0]) for field in STATE_DTYPE.names])
    with h5py.File(path, "w") as store:
        dataset = store.create_dataset("daily_states", shape=(0,), maxshape=(None,),
                                       chunks=True, compression="gzip", dtype=dtype)
        for snapshot in snapshots:
            records = to_structured(snapshot)
            old_size = len(dataset)
            dataset.resize(old_size + len(records), axis=0)
            dataset[old_size:] = records
        dataset.attrs["layout"] = "id, x, y, state, days; rows are appended by day"


def write_memmap(snapshot, path):
    records = to_structured(snapshot)
    mapped = np.memmap(path, dtype=STATE_DTYPE, mode="w+", shape=(len(records),))
    mapped[:] = records
    mapped.flush()
    return mapped
