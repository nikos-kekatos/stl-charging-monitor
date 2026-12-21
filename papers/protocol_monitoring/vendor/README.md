# DejaVu (not included)

`experiments/run_dejavu.py` and `experiments/declared_protocol.py` (without `--no-dejavu`) call DejaVu, the
past-time first-order temporal logic monitor of Havelund, Peled and Ulus, as `vendor/dejavu.jar`. The jar is not
part of this repository because its licence terms were not checked for redistribution.

What the authors used:

| Item | Value |
|---|---|
| File | `vendor/dejavu.jar` (6,523,538 bytes), main class `dejavu.Verify` |
| SHA-256 | `99fbc72ac9ba0dbf8051691f4c15958e1694345a025840acfd344d1eb66d58e1` |
| Built | 2026-07-11 with OpenJDK 11 from the DejaVu sources (<https://github.com/havelund/dejavu>), version 2.1 per `experiments/run_dejavu.py` |
| Java at run time | OpenJDK 11.0.27 (Amazon Corretto) |
| Scala compiler for the synthesised monitor | `scala-cli` 1.15.0, pinned to Scala 2.13.14 (Scala 3 rejects the generated Scala 2 code) |

To run the DejaVu steps, obtain or build the DejaVu jar from the upstream repository, put it at
`papers/protocol_monitoring/vendor/dejavu.jar`, and install Java 11 and `scala-cli`. A rebuilt jar will
generally not have the hash above. Every other step runs without DejaVu: `declared_protocol.py --no-dejavu` skips
the second implementation, and the Python automaton produces every comparator verdict used in this repository.

A second jar, `tpdejavu.jar`, was present in the authors' folder but no script of either paper uses it.
