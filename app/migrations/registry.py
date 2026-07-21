"""Passive registry for discovering and validating migrations."""

import importlib
import pkgutil
import threading
from typing import Type

from app.migrations.exceptions import (
    BrokenMigrationChainError,
    DuplicateMigrationError,
    InvalidManifestError,
    MigrationDiscoveryError,
)
from app.migrations.manifest import BaseMigration


class MigrationRegistry:
    """A strictly read-only catalog of migrations.
    
    Responsibilities:
    - Discover migration modules dynamically.
    - Validate structural integrity of manifests.
    - Guarantee deterministic ordering and contiguous chains per component.
    - Reject broken chains or duplicates.
    
    This class NEVER executes migrations, accesses AppData, or modifies state.
    It is thread-safe and discovery is idempotent.
    """

    def __init__(self) -> None:
        """Initialize an empty registry."""
        self._lock = threading.Lock()
        self._is_discovered = False
        
        # Keyed by component -> produces_schema -> migration class
        self._migrations_by_schema: dict[str, dict[int, Type[BaseMigration]]] = {}
        # Keyed by migration_id to detect ID collisions globally
        self._migrations_by_id: dict[str, Type[BaseMigration]] = {}

    def discover(self, package_name: str = "app.migrations.scripts") -> None:
        """Dynamically discover and register all migrations in a package.
        
        This method is thread-safe. If called multiple times, subsequent calls
        return immediately without duplicating work.
        
        Args:
            package_name: The fully qualified package name to scan.
            
        Raises:
            MigrationDiscoveryError: If any module fails to import, ensuring
                discovery fails clearly rather than producing an incomplete registry.
                Original tracebacks and SyntaxErrors are preserved in the exception.
        """
        with self._lock:
            if self._is_discovered:
                return
                
            try:
                package = importlib.import_module(package_name)
            except ImportError as e:
                raise MigrationDiscoveryError(f"Failed to import package '{package_name}': {e}") from e

            if not hasattr(package, "__path__"):
                raise MigrationDiscoveryError(f"'{package_name}' is not a valid package.")

            for _, module_name, is_pkg in pkgutil.iter_modules(package.__path__):
                if is_pkg:
                    continue
                
                full_module_name = f"{package_name}.{module_name}"
                try:
                    module = importlib.import_module(full_module_name)
                except Exception as e:
                    # By raising from e, the original SyntaxError or traceback is preserved
                    # for the developer, providing detailed diagnostics.
                    raise MigrationDiscoveryError(
                        f"Failed to import migration module '{full_module_name}': {e}"
                    ) from e
                    
                for attr_name in dir(module):
                    attr = getattr(module, attr_name)
                    if isinstance(attr, type) and issubclass(attr, BaseMigration) and attr is not BaseMigration:
                        self.register(attr)
                        
            self._is_discovered = True

    def register(self, migration_cls: Type[BaseMigration]) -> None:
        """Register a single migration class.
        
        Args:
            migration_cls: A subclass of BaseMigration.
            
        Raises:
            InvalidManifestError: If the manifest is missing or invalid.
            DuplicateMigrationError: If the ID is globally duplicated, or if the target 
                schema is duplicated within the same component.
        """
        if not hasattr(migration_cls, "manifest") or migration_cls.manifest is None:
            raise InvalidManifestError(f"Class '{migration_cls.__name__}' is missing a manifest.")

        manifest = migration_cls.manifest
        
        with self._lock:
            if manifest.migration_id in self._migrations_by_id:
                raise DuplicateMigrationError(f"Duplicate migration_id detected globally: {manifest.migration_id}")
                
            comp_dict = self._migrations_by_schema.setdefault(manifest.component, {})
            
            if manifest.produces_schema in comp_dict:
                raise DuplicateMigrationError(
                    f"Duplicate produces_schema detected in component '{manifest.component}': "
                    f"{manifest.produces_schema} (used by {manifest.migration_id})"
                )
                
            # For Phase 1, we strictly enforce linear, contiguous progression per component.
            for existing_cls in comp_dict.values():
                if existing_cls.manifest.requires_schema == manifest.requires_schema:
                    raise DuplicateMigrationError(
                        f"Duplicate requires_schema detected in component '{manifest.component}': "
                        f"{manifest.requires_schema} by {manifest.migration_id}. Branching is not supported."
                    )
                
            self._migrations_by_id[manifest.migration_id] = migration_cls
            comp_dict[manifest.produces_schema] = migration_cls

    def validate(self) -> None:
        """Perform a global integrity check on all registered components.
        
        Raises:
            BrokenMigrationChainError: If any component's registry contains unreachable gaps.
        """
        with self._lock:
            components = list(self._migrations_by_schema.keys())
            
        for component in components:
            migrations = self.get_all(component)
            if not migrations:
                continue

            # Enforce contiguous schema progression for Phase 1 per component
            for i in range(len(migrations) - 1):
                current_mig = migrations[i]
                next_mig = migrations[i + 1]
                if current_mig.manifest.produces_schema != next_mig.manifest.requires_schema:
                    raise BrokenMigrationChainError(
                        f"Broken schema chain in '{component}': {current_mig.manifest.migration_id} produces "
                        f"{current_mig.manifest.produces_schema}, but the next migration "
                        f"({next_mig.manifest.migration_id}) requires {next_mig.manifest.requires_schema}."
                    )

    def get_all(self, component: str) -> list[Type[BaseMigration]]:
        """Return all registered migrations for a component, sorted strictly by requires_schema.
        
        Args:
            component: The target component (e.g., "config").
            
        Returns:
            A list of BaseMigration subclasses.
        """
        with self._lock:
            comp_dict = self._migrations_by_schema.get(component, {})
            return sorted(comp_dict.values(), key=lambda cls: cls.manifest.requires_schema)

    def get_by_schema(self, component: str, produces_schema: int) -> Type[BaseMigration] | None:
        """Return the specific migration that produces the requested schema for a component.
        
        Args:
            component: The target component.
            produces_schema: The target schema integer.
            
        Returns:
            The matching BaseMigration subclass, or None.
        """
        with self._lock:
            return self._migrations_by_schema.get(component, {}).get(produces_schema)

    def get_chain(self, component: str, current_schema: int, target_schema: int) -> list[Type[BaseMigration]]:
        """Resolve a contiguous migration chain between two schemas for a component.
        
        Performance: O(N) where N is the number of migrations for the component. Sorting
        takes O(N log N), making this extremely fast even for hundreds of migrations.
        
        Args:
            component: The target component.
            current_schema: The starting schema version.
            target_schema: The desired final schema version.
            
        Returns:
            A strictly ordered list of migrations to execute.
            
        Raises:
            BrokenMigrationChainError: If the chain is incomplete or cannot reach the target.
        """
        if current_schema >= target_schema:
            return []
            
        chain = []
        schema_tracker = current_schema
        
        for cls in self.get_all(component):
            manifest = cls.manifest
            if manifest.requires_schema < schema_tracker:
                continue
                
            if manifest.requires_schema == schema_tracker:
                chain.append(cls)
                schema_tracker = manifest.produces_schema
                if schema_tracker == target_schema:
                    break
            else:
                raise BrokenMigrationChainError(
                    f"Chain broken for '{component}' at schema {schema_tracker}. "
                    f"Next available migration requires {manifest.requires_schema}."
                )
                
        if schema_tracker < target_schema:
            raise BrokenMigrationChainError(
                f"Chain for '{component}' cannot reach target {target_schema}. "
                f"Reached {schema_tracker} and stopped."
            )
            
        if schema_tracker > target_schema:
            raise BrokenMigrationChainError(
                f"Chain overshoot for '{component}': Reached schema {schema_tracker}, "
                f"but target was {target_schema}."
            )
            
        return chain
