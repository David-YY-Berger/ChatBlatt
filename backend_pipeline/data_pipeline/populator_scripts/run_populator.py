"""Explicit command-line entry point for population operations."""

import argparse
import importlib
import inspect

from backend_pipeline.data_pipeline.DBScriptParentClass import DBParentClass


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("class_path", help="Full module and class name of the populator")
    parser.add_argument("operation", help="Public, no-argument operation to run")
    parser.add_argument(
        "--apply", action="store_true",
        help="Disable the default dry run for DBApplyMergeDecisions",
    )
    args = parser.parse_args(argv)
    module_name, separator, class_name = args.class_path.rpartition(".")
    prefix = "backend_pipeline.data_pipeline.populator_scripts."
    if not separator or not module_name.startswith(prefix):
        parser.error("class_path must name a class in the populator_scripts package")
    module = importlib.import_module(module_name)
    cls = getattr(module, class_name)
    if not isinstance(cls, type) or not issubclass(cls, DBParentClass) or cls is DBParentClass:
        parser.error("class_path must name a populator class")
    if args.operation.startswith("_") or args.operation in {"setup", "close", "initialize_class", "get_query"}:
        parser.error("operation must be a public population operation")
    instance = cls()
    operation = getattr(instance, args.operation)
    if not callable(operation):
        parser.error("operation must be callable")
    try:
        inspect.signature(operation).bind()
    except TypeError as exc:
        parser.error(f"operation requires arguments: {exc}")
    if args.apply:
        if class_name != "DBApplyMergeDecisions" or module_name != prefix + "merge_scripts.DBApplyMergeDecisions":
            parser.error("--apply is only supported for DBApplyMergeDecisions")
        instance.dry_run = False

    cls.initialize_class()
    try:
        instance.setup()
    except BaseException:
        cls.db_api.disconnect()
        raise
    try:
        operation()
    finally:
        instance.close()


if __name__ == "__main__":
    main()
