# Persistence rationale

### PER-1 No Query or Modifying

An `@Query` string bypasses Kotlin's compile-time type checking, leaks JPQL/SQL into the API surface, breaks IDE renames, and encourages one-off queries that fragment the data-access layer. `@Modifying`'s `clearAutomatically`/`flushAutomatically` traps become something you manage by hand.

### PER-2 Repository fragments

Registering a fragment separately can create another injection candidate alongside the composed repository and obscure which implementation is in use.

### PER-3 Query boundaries

The use case owns the transaction across repository calls. Joining multiple collections multiplies rows, and applying a page limit to joined rows can truncate a parent or force in-memory paging.

### PER-4 Projections

A projection duplicates a field selection and mapping contract. A measured reduction in transferred data can justify maintaining that second shape.

An unbounded scan and a value the database computes have no entity form: loading the rows would exhaust memory, and no entity carries a rank.

### PER-5 Query complexity

A single equality predicate is easy to read in a name. Optional filters, joins and paging are easier to verify when the query shows each clause.

### PER-6 Query skeleton stays inline

QueryDSL is most readable when it maps 1:1 to the SQL that runs. Extracting the skeleton into a generic helper hides "exactly which query does this method run" from the call site. That duplication is not something to remove; extracting a `by()` predicate, reused across the id query and the count query, is encouraged.

### PER-7 Query aliases

A self-join needs two distinguishable roles for the same table. A role-based alias makes an accidentally reversed join easier to spot.

### PER-8 countGroupedBy naming

`countBy*` is a Spring Data derived-query prefix, so `countByStatus(query)` reads as "count filtered by status." When the meaning is "count grouped by status," a `GroupedBy` token separates that axis.

### PER-9 Optional, references and unbounded reads

`Optional` in Kotlin duplicates the nullable type and adds a second idiom for the same read. `getReferenceById` on an id nobody checked trades one SELECT for an error that arrives late and as the wrong status; on a row the transaction already holds it is only the foreign key, which is why it is limited rather than banned. A bare `findAll()` works on the day's data and grows into the outage; requiring a bound makes the author say what limits the result.

### PER-10 Read limits

A query that fits a small fixture may exhaust the process as the table grows. Verify where its upper bound comes from.

### PER-11 Query inputs

A shared input keeps optional filters consistent between list and count paths while separate operations expose their different result costs.

### PER-12 One list method

A derived `findAllByX` is the first of a family: the next condition adds `findAllByXAndY`, then a fetch-graph variant, and callers must know which one filters what. One `listByQuery` whose Query class grows by a field keeps a single place to read what the list can be filtered by, and starting that way from the first read removes the later migration and the judgment of when two reads are "variations" of each other.

### PER-13 Page construction

A partial page can supply evidence about total size. A deferred count lets the paging utility avoid a separate query when that evidence is sufficient.

### PER-14 Empty filters and stable ordering

If an empty list meant "no condition", a filter computed from the caller's allowances would turn an empty allowance into every row, and a client's "nothing selected" into "everything". Null = no condition, empty = no rows is the one meaning that can never widen a result.

Offset paging over a non-unique sort key (`createdAt`) lets equal-key rows swap between page queries, so a row is skipped on one page and repeated on the next. The id as the last key makes the order total (PER-15).

### PER-15 Stable order

Equal sort values can appear in different orders between reads. A unique final key keeps page boundaries deterministic for unchanged data.

### PER-16 Sortable properties

`?sort=` is client input that becomes SQL. Without an allow-list it reaches unindexed columns, implicit joins and fields the client may not see, and an expensive sort is a cheap way to load the database.

A cursor list needs the same allow-list. It has no `Pageable` because a page number would contradict the cursor.

### PER-17 Half-open ranges

An inclusive end needs a "last instant", and every way of writing one is wrong at some precision; `[from, to)` needs none, and adjacent ranges tile without sharing a row.

### PER-18 Native SQL binding

Reading rows as positional `Array<*>` with `(row[i] as Number)` casts fails with a `ClassCastException` when a column is reordered, and interpolating SQL text is one edit away from injection. Bound parameters and `Tuple` aliases fail loudly by name.

### PER-19 Consistent relational identifiers

A single ID type makes repository signatures, service calls and API identifiers predictable across domains. A separate business key can change without rewriting references. The four other cases are closed and each can be checked, so a different key is a decision a reader can test, not a preference.

### PER-20 Column mapping

Repeating inferred column metadata creates a second place for naming and type decisions to drift. Explicit metadata is useful where the schema differs.

### PER-21 Entity mapping choices

- **`@ManyToOne` inside a domain, an id across domains** — inside a domain a raw id field leaves the repository unable to take the parent instance and grows workarounds, so the reference is an association. Across domains the association was the earlier rule too; it let one domain's query fetch and lazily load another domain's rows, which is the coupling SVC-21 and SVC-20 keep out of the Services. An id stops at the boundary: the other domain's data comes from its Service, and the foreign key in the migration still guards integrity.
- **`@Enumerated(STRING)`** — ordinals break when constants are reordered.
- **`protected set`** — public setters let any caller bypass the transition methods that carry the guards and the ARC-11 change log.
- **Derived values are computed (PER-28)** — a stored copy of what other properties determine can disagree with them, and every new input adds a synchronization point in each transition method. A getter cannot be wrong. The cost is that QueryDSL cannot read it, which is why a value a query must filter or sort on in the database is the exception.
- **`Persistable` only for bulk inserts** — with an application-assigned id, `save` takes the merge path and issues a SELECT first. That costs one query per row in `saveAll` batches but nothing measurable for single saves, while `Persistable` adds a `new` flag every entity would have to maintain.

### PER-22 Enum storage

An ordinal changes meaning when declarations move. Storing a name preserves that meaning across reordering and makes a rename an explicit migration concern.

A stored form another program owns is a contract, and mapping it as a string would fail on the first read or write.

### PER-23 State ownership

Unrestricted setters allow callers to change one field of a transition and omit a related timestamp or guard.

### PER-24 Transition names

Naming the action lets multiple legitimate causes share the same transition without exposing its internal state representation.

### PER-25 Newness detection

An assigned identifier can make a fresh entity look existing during a bulk save. Explicit newness avoids unnecessary existence work where the distinction matters.

### PER-26 Reserved words and the Column exception

When an entity name is a Kotlin/Java reserved word, QueryDSL generates `keyword$`; for a reserved-word property, kapt silently skips the Q-class path. Avoiding reserved words avoids both.

### PER-27 Entity dependencies

An entity loaded by persistence must behave without container injection. A delegated getter can conceal a relation access, so a read must account for that dependency.

### PER-28 Derived values

A stored copy can disagree with its inputs after one update path forgets to refresh it. Computing a cheap value removes that synchronization burden.

### PER-29 Plain entity classes

A Kotlin `data class` derives equality and hashing from every property, which for an entity means lazy loading, recursion through bidirectional relations and a hash that moves when a field changes. Hibernate already guarantees one instance per row inside a persistence context, so default identity is the correct equality there.

### PER-30 JSON mapping

The JDBC binding and the declared SQL type answer separate questions. A schema that validates can still receive the wrong parameter type on insert.

### PER-31 JSON queries

One extraction helper keeps text comparisons consistent across filters and ordering. A numeric-looking string can sort differently from a number.

A declared numeric type makes the number the meaning of the field, and one shared expression keeps the cast and its type test together.

### PER-32 Immutable insert-only JSONB entities

When a nested collection goes into a `@JdbcTypeCode(SqlTypes.JSON)` field, Hibernate's JSON type does not deep-copy the snapshot, so the entity is judged dirty on every flush — one extra UPDATE per row right after the INSERT, rewriting the same value. It does not reproduce with a flat map, which makes it hard to spot.

### PER-33 Payload normalization

A provider can change spelling or add sensitive data without warning. Normalizing known fields limits what enters the persistent contract.

### PER-34 Vector operations

Distance expressions must agree on the metric and dimensions. A model change can invalidate a literal dimension buried in one query.

### PER-35 Soft delete through a switchable filter

Repeating `deletedAt.isNull` in every query leaves one forgotten predicate enough to show deleted rows to ordinary users. A filter that is on by default removes that mistake. It has to be one that can be switched off, because some paths read deleted rows on purpose — a super-admin screen, audit and history lookups: `@SQLRestriction` and `@SoftDelete` cannot be disabled and would push those reads into native SQL or a second mapping of the table. A Hibernate `@Filter` does not apply to a lookup by primary key, so the Service still drops a deleted row after `findById`; that keeps a to-one association to a deleted row loadable instead of failing on access.

### PER-36 Active-row uniqueness

A deleted row still occupies an ordinary unique index. Restricting the index to active rows permits reuse while preventing two live owners.

### PER-37 Child lifecycle

An owned child can disappear with its parent. Cascading in the reverse direction risks deleting a parent still used by other children.

### PER-38 Orphan-removal collections

Hibernate tracks removed children through the collection instance it handed out. Reassigning the property looks like the simplest way to replace the set and fails only at flush, away from the line that caused it.

### PER-39 Delete strategy

Bulk operations bypass managed entity state. A later entity removal in the same path can act on stale data or invoke callbacks inconsistently.

### PER-40 Redis TTL extension uses EXPIRE

Spring Data Redis `save` deletes and rewrites the key and refreshes `@Indexed` secondary indexes, and that path issues a Redis `KEYS` command per index. Redis is single-threaded, so a re-save on a hot request path stalls every other client. Spring Data Redis also populates only constructor properties on read, so the PER-23 `protected set` shape cannot apply to a `@RedisHash` entity.

### PER-41 Shared migration history

A database that already applied a migration retains its checksum. Editing that file makes existing and fresh environments disagree about the upgrade path.

### PER-42 Constraint names

A predictable identifier lets operators match a uniqueness failure to the relevant columns without relying on a generated database name.

### PER-43 Indexes and online migrations

PostgreSQL leaves foreign keys unindexed, so a cascade delete or a lookup by parent scans the child table once the table grows. Index builds and constraint checks lock out writes on large tables; `CONCURRENTLY`, `NOT VALID` and `lock_timeout` keep a deployment from stalling production traffic behind a migration.

### PER-44 Online migrations

A long scan under a write-blocking lock can stop application traffic. Separating construction and validation lets each phase use the narrowest practical lock.

### PER-45 Stored enum names

The column holds the constant's name, so a rename in Kotlin leaves rows that no constant matches, and they fail on load — in production, on the first read of an old row, not in a test whose schema and data are new. Tying the data migration to the same change is the only point where the author still knows the old name.

### PER-46 Primary key upgrades

A fresh database can validate the new mapping while an older writer still omits a newly required ID. Even an upsert for an existing business key can fail the new constraint before reaching its update path. Running the actual queries across the supported upgrade and rollback paths exposes this mismatch.
