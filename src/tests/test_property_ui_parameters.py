"""
Property-based tests for UI parameter updates.

These tests use Hypothesis to verify correctness properties across
randomly generated inputs.

Feature: ui-parameter-updates
"""
import pytest
import sys
import os
from types import SimpleNamespace

# Add src directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from data_tab import DataTab
from hypothesis import given, strategies as st, settings


def format_b_reset_with_sigma(specimen):
    return DataTab._format_b_reset_with_sigma(SimpleNamespace(current_specimen=specimen))


def calculate_k_addk_ratio(specimen):
    return DataTab._calculate_k_addk_ratio(SimpleNamespace(current_specimen=specimen))


class TestBResetFormattingProperty:
    """Property tests for B_reset ±2σ formatting.
    
    Property 1: B_reset ±2σ Formatting Correctness
    
    For any specimen with valid B_reset and B_resetsigma values 
    (both non-None numeric values), the formatted display string 
    SHALL contain the B_reset value and the calculated 2*B_resetsigma 
    uncertainty value.
    
    **Validates: Requirements 1.1, 1.2**
    """
    
    @given(
        b_reset=st.floats(min_value=0.01, max_value=1000.0, allow_nan=False, allow_infinity=False),
        b_sigma=st.floats(min_value=0.001, max_value=100.0, allow_nan=False, allow_infinity=False)
    )
    @settings(max_examples=100)
    def test_b_reset_formatting_contains_correct_values(self, b_reset, b_sigma):
        """Property 1: B_reset ±2σ Formatting Correctness
        
        For any specimen with valid B_reset and B_resetsigma values,
        the formatted string SHALL contain the B_reset value and 
        the calculated 2*B_resetsigma uncertainty value.
        
        **Validates: Requirements 1.1, 1.2**
        """
        # Create specimen with valid values
        specimen = SimpleNamespace(B_reset=b_reset, B_resetsigma=b_sigma)
        
        # Format the value
        result = format_b_reset_with_sigma(specimen)
        
        # Property: result should not be "--" for valid inputs
        assert result != "--", f"Expected formatted string, got '--' for B_reset={b_reset}, B_resetsigma={b_sigma}"
        
        # Property: result should contain "±" separator
        assert "±" in result, f"Expected '±' in result, got: {result}"
        
        # Property: result should contain the correctly formatted B_reset value
        expected_b_reset_str = f"{b_reset:.2f}"
        assert expected_b_reset_str in result, f"Expected '{expected_b_reset_str}' in result, got: {result}"
        
        # Property: result should contain the correctly calculated 2*sigma value
        expected_sigma_2 = 2 * b_sigma
        expected_sigma_str = f"{expected_sigma_2:.2f}"
        assert expected_sigma_str in result, f"Expected '{expected_sigma_str}' in result, got: {result}"
        
        # Property: result format should be "value ± uncertainty"
        parts = result.split("±")
        assert len(parts) == 2, f"Expected format 'value ± uncertainty', got: {result}"
        
        # Verify the parsed values match
        parsed_b_reset = float(parts[0].strip())
        parsed_sigma_2 = float(parts[1].strip())
        
        assert abs(parsed_b_reset - b_reset) < 0.01, f"Parsed B_reset {parsed_b_reset} doesn't match input {b_reset}"
        assert abs(parsed_sigma_2 - expected_sigma_2) < 0.01, f"Parsed sigma {parsed_sigma_2} doesn't match expected {expected_sigma_2}"


class TestSlopHtslopRatioProperty:
    """Property tests for Slop/HTslop ratio calculation.
    
    Property 4: Slop/HTslop Ratio Calculation Correctness
    
    For any specimen with valid kbanc and addk values 
    (both non-None and addk ≠ 0), the Slop/HTslop ratio 
    SHALL equal kbanc divided by addk.
    
    **Validates: Requirements 4.3**
    """
    
    @given(
        kbanc=st.floats(min_value=-1000.0, max_value=1000.0, allow_nan=False, allow_infinity=False),
        addk=st.floats(min_value=0.001, max_value=1000.0, allow_nan=False, allow_infinity=False)
    )
    @settings(max_examples=100)
    def test_slop_htslop_ratio_calculation_positive_addk(self, kbanc, addk):
        """Property 4: Slop/HTslop Ratio Calculation Correctness (positive addk)
        
        For any specimen with valid kbanc and positive addk values,
        the Slop/HTslop ratio SHALL equal kbanc divided by addk.
        
        **Validates: Requirements 4.3**
        """
        # Create specimen with valid values
        specimen = SimpleNamespace(kbanc=kbanc, addk=addk)
        
        # Calculate the ratio
        result = calculate_k_addk_ratio(specimen)
        
        # Property: result should not be "--" for valid inputs
        assert result != "--", f"Expected formatted ratio, got '--' for kbanc={kbanc}, addk={addk}"
        
        # Property: result should be a valid float string
        try:
            parsed_ratio = float(result)
        except ValueError:
            pytest.fail(f"Result '{result}' is not a valid float")
        
        # Property: the ratio should equal kbanc / addk (within floating point tolerance)
        expected_ratio = kbanc / addk
        
        # Allow for rounding differences (result is formatted to 2 decimal places)
        assert abs(parsed_ratio - expected_ratio) < 0.01, \
            f"Parsed ratio {parsed_ratio} doesn't match expected {expected_ratio} (kbanc={kbanc}, addk={addk})"
    
    @given(
        kbanc=st.floats(min_value=-1000.0, max_value=1000.0, allow_nan=False, allow_infinity=False),
        addk=st.floats(min_value=-1000.0, max_value=-0.001, allow_nan=False, allow_infinity=False)
    )
    @settings(max_examples=100)
    def test_slop_htslop_ratio_calculation_negative_addk(self, kbanc, addk):
        """Property 4: Slop/HTslop Ratio Calculation Correctness (negative addk)
        
        For any specimen with valid kbanc and negative addk values,
        the Slop/HTslop ratio SHALL equal kbanc divided by addk.
        
        **Validates: Requirements 4.3**
        """
        # Create specimen with valid values
        specimen = SimpleNamespace(kbanc=kbanc, addk=addk)
        
        # Calculate the ratio
        result = calculate_k_addk_ratio(specimen)
        
        # Property: result should not be "--" for valid inputs
        assert result != "--", f"Expected formatted ratio, got '--' for kbanc={kbanc}, addk={addk}"
        
        # Property: result should be a valid float string
        try:
            parsed_ratio = float(result)
        except ValueError:
            pytest.fail(f"Result '{result}' is not a valid float")
        
        # Property: the ratio should equal kbanc / addk (within floating point tolerance)
        expected_ratio = kbanc / addk
        
        # Allow for rounding differences (result is formatted to 2 decimal places)
        assert abs(parsed_ratio - expected_ratio) < 0.01, \
            f"Parsed ratio {parsed_ratio} doesn't match expected {expected_ratio} (kbanc={kbanc}, addk={addk})"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
