# Solution: Keep text and vector in sync

The variant changes one thing in [lab.py](lab.py): the database. Run it with `--variant real-postgres` added to the
[lesson command](README.md).

| Another writer changes | sqlite fixture | PostgreSQL 16 |
| --- | --- | --- |
| nothing | applied | applied |
| the text | `changed`, edit kept | `changed`, edit kept |
| the metadata | applied, edit lost | `changed`, edit kept |

The guard is one statement, `UPDATE ... WHERE id = %s AND text = %s AND CAST(metadata AS jsonb) = ...`. A row that no
longer matches gives a row count of 0, which the connector reports as `changed`. Strike again after you read the new
value. Test this condition on the database you run, not on the fixture.

The lab reaches the server through `psql`, with a small class that stands in for a connection. It is not psycopg: check
how your driver reports `rowcount` and turns parameters into `jsonb` and `uuid` before you rely on it.

The connector names no vector column here and leaves the embedding as it was, so it still encodes the old text.
Vector search behaviour needs the pgvector extension and was not run. To keep them in step, re-embed the row in your
own application after a strike.
