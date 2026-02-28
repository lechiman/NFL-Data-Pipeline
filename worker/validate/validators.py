"""Data validation utilities."""
from typing import List, Dict, Any, Set
import logging
from worker.config import Config
from worker.utils.logging_utils import setup_logger


logger = setup_logger("validate.validators")


class ValidationError(Exception):
    """Raised when validation fails."""
    pass


class ValidationResult:
    """Result of a validation check."""
    
    def __init__(self, passed: bool, message: str, details: Dict[str, Any] = None):
        self.passed = passed
        self.message = message
        self.details = details or {}
    
    def __repr__(self) -> str:
        status = "✓" if self.passed else "✗"
        return f"{status} {self.message}"


def validate_row_count(
    data: List[Dict[str, Any]],
    expected_min: int = 1,
    expected_max: int = None
) -> ValidationResult:
    """Validate that data has expected number of rows."""
    count = len(data)
    
    if count < expected_min:
        return ValidationResult(
            passed=False,
            message=f"Row count {count} below minimum {expected_min}",
            details={"count": count, "expected_min": expected_min}
        )
    
    if expected_max and count > expected_max:
        return ValidationResult(
            passed=False,
            message=f"Row count {count} exceeds maximum {expected_max}",
            details={"count": count, "expected_max": expected_max}
        )
    
    return ValidationResult(
        passed=True,
        message=f"Row count validation passed: {count} rows",
        details={"count": count}
    )


def validate_null_percentage(
    data: List[Dict[str, Any]],
    required_fields: List[str]
) -> ValidationResult:
    """Validate that required fields don't have too many nulls."""
    if not data:
        return ValidationResult(passed=True, message="No data to validate")
    
    total_rows = len(data)
    null_counts = {field: 0 for field in required_fields}
    
    for row in data:
        for field in required_fields:
            if row.get(field) is None:
                null_counts[field] += 1
    
    failures = []
    for field, null_count in null_counts.items():
        null_percentage = null_count / total_rows
        if null_percentage > Config.MAX_NULL_PERCENTAGE:
            failures.append(f"{field}: {null_percentage:.1%}")
    
    if failures:
        return ValidationResult(
            passed=False,
            message=f"Null percentage exceeded for fields: {', '.join(failures)}",
            details={"null_counts": null_counts, "total_rows": total_rows}
        )
    
    return ValidationResult(
        passed=True,
        message=f"Null validation passed for {len(required_fields)} fields",
        details={"null_counts": null_counts}
    )


def validate_duplicates(
    data: List[Dict[str, Any]],
    unique_keys: List[str]
) -> ValidationResult:
    """Validate that there are no duplicate records based on unique keys."""
    if not data:
        return ValidationResult(passed=True, message="No data to validate")
    
    seen: Set[tuple] = set()
    duplicates = []
    
    for i, row in enumerate(data):
        # Create tuple of values for unique keys
        key_values = tuple(row.get(key) for key in unique_keys)
        
        if key_values in seen:
            duplicates.append((i, key_values))
        else:
            seen.add(key_values)
    
    if duplicates:
        return ValidationResult(
            passed=False,
            message=f"Found {len(duplicates)} duplicate records",
            details={"duplicates": duplicates[:10], "total": len(duplicates)}
        )
    
    return ValidationResult(
        passed=True,
        message=f"No duplicates found (checked {len(data)} rows)",
        details={"unique_count": len(seen)}
    )


def validate_foreign_keys(
    data: List[Dict[str, Any]],
    fk_field: str,
    valid_ids: Set[int]
) -> ValidationResult:
    """Validate that foreign key references exist."""
    if not data:
        return ValidationResult(passed=True, message="No data to validate")
    
    invalid_refs = []
    
    for i, row in enumerate(data):
        fk_value = row.get(fk_field)
        if fk_value is not None and fk_value not in valid_ids:
            invalid_refs.append((i, fk_value))
    
    if invalid_refs:
        return ValidationResult(
            passed=False,
            message=f"Found {len(invalid_refs)} invalid {fk_field} references",
            details={"invalid_refs": invalid_refs[:10], "total": len(invalid_refs)}
        )
    
    return ValidationResult(
        passed=True,
        message=f"All {fk_field} references valid",
        details={"checked_count": len(data)}
    )


def validate_data_quality(
    data: List[Dict[str, Any]],
    required_fields: List[str],
    unique_keys: List[str],
    data_type: str = "unknown"
) -> List[ValidationResult]:
    """
    Run comprehensive data quality checks.
    
    Args:
        data: List of data dictionaries
        required_fields: Fields that should not be mostly null
        unique_keys: Fields that define uniqueness
        data_type: Type of data for logging
    
    Returns:
        List of validation results
    """
    logger.info(f"Validating {data_type} data quality")
    
    results = [
        validate_row_count(data),
        validate_null_percentage(data, required_fields),
        validate_duplicates(data, unique_keys),
    ]
    
    # Log results
    for result in results:
        if result.passed:
            logger.info(str(result))
        else:
            logger.error(str(result))
    
    return results


def all_validations_passed(results: List[ValidationResult]) -> bool:
    """Check if all validation results passed."""
    return all(r.passed for r in results)

