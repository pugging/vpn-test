# Style and conventions

The codebase is simple script-style Python rather than packaged application code. It uses module-level constants, procedural helper functions, and a `main()` entrypoint guarded by `if __name__ == "__main__"`. Comments and console messages are mostly Russian, while target quiz text/UI selectors are Polish/Moodle-oriented.

No type hints, formatter config, test framework, package metadata, or requirements file are present. Existing style uses broad `try/except` blocks and direct `print()` logging. Follow this style for small changes unless asked to clean up architecture.