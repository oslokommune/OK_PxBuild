import time

import pytest
from pxbuild.models.output.pxfile.util._px_valuetype import _PxData, _PxStringList


def test_pxstringlist_wrong_type_raises():
    with pytest.raises(ValueError, match="list_of_strings must be list not <class 'str'>"):
        _PxStringList("a string")


def test_pxstringlist_empty_raises():
    with pytest.raises(ValueError, match="list_of_strings must have a least one value"):
        _PxStringList([])


def _data_string_cell_by_cell(data, columns_per_line):
    """The previous implementation of _PxData.__str__, kept as the reference."""
    data_string = ""
    for i, data_cell in enumerate(data):
        if i > 0:
            if i % columns_per_line == 0:
                data_string += "\n"
            else:
                data_string += " "
        data_string += data_cell
    return data_string


@pytest.mark.parametrize("cells,columns_per_line", [
    (0, 3), (1, 1), (1, 4), (5, 1), (6, 3), (7, 3), (12, 12), (13, 12), (100, 7),
])
def test_pxdata_str_is_unchanged(cells, columns_per_line):
    data = [str(i) if i % 5 else '".."' for i in range(cells)]
    assert str(_PxData(data, columns_per_line)) == _data_string_cell_by_cell(data, columns_per_line)


def test_pxdata_str_is_linear_in_the_number_of_cells():
    # Two million cells: the cell-by-cell version took about 10 s on a laptop, this one
    # about 0.1 s. The limit leaves a wide margin either way.
    data = ["12345.6"] * 2_000_000
    start = time.perf_counter()
    text = str(_PxData(data, 12))
    assert time.perf_counter() - start < 2.0
    assert text.count("\n") == 2_000_000 // 12 - (2_000_000 % 12 == 0)
