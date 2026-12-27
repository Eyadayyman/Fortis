"""Compatibility shim for Windows Smart App Control.

Smart App Control can block grpc's cygrpc.dll. chromadb only needs grpc
for an optional OpenTelemetry exporter, which Fortis never uses (no
telemetry). If grpc cannot load, register a stand-in so chromadb imports.
"""
import sys
import types


def apply() -> None:
    try:
        import grpc  # noqa: F401
        return  # grpc works, change nothing
    except ImportError:
        pass
    name = "opentelemetry.exporter.otlp.proto.grpc.trace_exporter"
    stub = types.ModuleType(name)
    stub.OTLPSpanExporter = object
    sys.modules[name] = stub


apply()