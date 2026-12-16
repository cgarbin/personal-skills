from chunker import chunk


def test_table_block_not_split():
    text = "| a | b |\n| --- | --- |\n\n| 1 | 2 |"
    assert len(chunk(text)) == 1
