"""
Unit tests for configuration verification.

These tests verify that the configuration changes for UI parameter updates
are correctly implemented in config.py and menu_manager.py.

Requirements: 1.1, 2.1, 3.1, 3.2, 3.3, 4.1, 4.2, 4.3, 4.6
"""
import pytest
import sys
import os

# Add src directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import LayoutConfig
from menu_manager import ExportManager


class TestTopParameterLabels:
    """Test TOP_PARAMETER_LABELS contains correct labels.
    
    Requirements: 1.1, 2.1
    """
    
    def test_b_reset_label_present(self):
        """Verify B_reset label is present in TOP_PARAMETER_LABELS.
        
        Requirements: 1.1
        """
        labels = LayoutConfig.TOP_PARAMETER_LABELS
        # Check that the B_reset label is present
        b_reset_label = labels[0]
        assert "B_{reset}" in b_reset_label or "B_reset" in b_reset_label, \
            f"Expected B_reset label in position 0, got: {b_reset_label}"
    
    def test_b_lab_label_present(self):
        """Verify B_lab label is present in TOP_PARAMETER_LABELS.
        
        Requirements: 2.1
        """
        labels = LayoutConfig.TOP_PARAMETER_LABELS
        # Check that B_lab label is present (should be in row 2, first column)
        b_lab_label = labels[3]  # Index 3 is row 2, column 1
        assert "B_{lab}" in b_lab_label or "B_lab" in b_lab_label, \
            f"Expected B_lab label in position 3, got: {b_lab_label}"
    
    def test_top_parameter_labels_count(self):
        """Verify TOP_PARAMETER_LABELS has exactly 6 labels (2 rows x 3 columns)."""
        labels = LayoutConfig.TOP_PARAMETER_LABELS
        assert len(labels) == 6, f"Expected 6 labels, got {len(labels)}"
    
    def test_top_parameter_attrs_match_labels(self):
        """Verify TOP_PARAMETER_ATTRS has same count as labels."""
        labels = LayoutConfig.TOP_PARAMETER_LABELS
        attrs = LayoutConfig.TOP_PARAMETER_ATTRS
        assert len(attrs) == len(labels), \
            f"Labels count ({len(labels)}) doesn't match attrs count ({len(attrs)})"


class TestSideParameterLabels:
    """Test SIDE_PARAMETER_LABELS contains new parameters.
    
    Requirements: 4.1, 4.2, 4.3, 4.6
    """
    
    def test_slop_label_present(self):
        """Verify Slop label is present in SIDE_PARAMETER_LABELS.
        
        Requirements: 4.1
        """
        labels = LayoutConfig.SIDE_PARAMETER_LABELS
        slop_found = any("Slop" in label and "HTslop" not in label for label in labels)
        assert slop_found, "Expected 'Slop' label in SIDE_PARAMETER_LABELS"
    
    def test_htslop_label_present(self):
        """Verify HTslop label is present in SIDE_PARAMETER_LABELS.
        
        Requirements: 4.2
        """
        labels = LayoutConfig.SIDE_PARAMETER_LABELS
        htslop_found = any("HTslop" in label for label in labels)
        assert htslop_found, "Expected 'HTslop' label in SIDE_PARAMETER_LABELS"
    
    def test_slop_htslop_ratio_label_present(self):
        """Verify Slop/HTslop label is present in SIDE_PARAMETER_LABELS.
        
        Requirements: 4.3
        """
        labels = LayoutConfig.SIDE_PARAMETER_LABELS
        ratio_found = any("Slop/HTslop" in label for label in labels)
        assert ratio_found, "Expected 'Slop/HTslop' label in SIDE_PARAMETER_LABELS"
    
    def test_new_parameters_after_beta(self):
        """Verify new parameters (Slop, HTslop, Slop/HTslop) are positioned after β.
        
        Requirements: 4.6
        """
        labels = LayoutConfig.SIDE_PARAMETER_LABELS
        
        # Find index of beta
        beta_index = None
        for i, label in enumerate(labels):
            if "beta" in label or "β" in label:
                beta_index = i
                break
        
        assert beta_index is not None, "Beta label not found in SIDE_PARAMETER_LABELS"
        
        # Verify Slop, HTslop, Slop/HTslop come after beta
        remaining_labels = labels[beta_index + 1:]
        assert len(remaining_labels) >= 3, \
            f"Expected at least 3 labels after β, got {len(remaining_labels)}"
        
        # Check the order: Slop, HTslop, Slop/HTslop
        assert "Slop" in remaining_labels[0] and "HTslop" not in remaining_labels[0], \
            f"Expected 'Slop' after β, got: {remaining_labels[0]}"
        assert "HTslop" in remaining_labels[1], \
            f"Expected 'HTslop' after Slop, got: {remaining_labels[1]}"
        assert "Slop/HTslop" in remaining_labels[2], \
            f"Expected 'Slop/HTslop' after HTslop, got: {remaining_labels[2]}"
    
    def test_side_parameter_attrs_match_labels(self):
        """Verify SIDE_PARAMETER_ATTRS has same count as labels."""
        labels = LayoutConfig.SIDE_PARAMETER_LABELS
        attrs = LayoutConfig.SIDE_PARAMETER_ATTRS
        assert len(attrs) == len(labels), \
            f"Labels count ({len(labels)}) doesn't match attrs count ({len(attrs)})"
    
    def test_side_parameter_attrs_contain_new_attributes(self):
        """Verify SIDE_PARAMETER_ATTRS contains kbanc, addk, k_addk_ratio."""
        attrs = LayoutConfig.SIDE_PARAMETER_ATTRS
        assert "kbanc" in attrs, "Expected 'kbanc' in SIDE_PARAMETER_ATTRS"
        assert "addk" in attrs, "Expected 'addk' in SIDE_PARAMETER_ATTRS"
        assert "k_addk_ratio" in attrs, "Expected 'k_addk_ratio' in SIDE_PARAMETER_ATTRS"


class TestExportColumns:
    """Test EXPORT_COLUMNS contains renamed columns.
    
    Requirements: 3.1, 3.2, 3.3
    """
    
    def test_slop_column_header(self):
        """Verify 'Slop' column header is present in EXPORT_COLUMNS.
        
        Requirements: 3.1
        """
        columns = ExportManager.EXPORT_COLUMNS
        headers = [col[0] for col in columns]
        assert "Slop" in headers, "Expected 'Slop' column header in EXPORT_COLUMNS"
    
    def test_htslop_column_header(self):
        """Verify 'HTslop' column header is present in EXPORT_COLUMNS.
        
        Requirements: 3.2
        """
        columns = ExportManager.EXPORT_COLUMNS
        headers = [col[0] for col in columns]
        assert "HTslop" in headers, "Expected 'HTslop' column header in EXPORT_COLUMNS"
    
    def test_slop_htslop_ratio_column_header(self):
        """Verify 'Slop/HTslop' column header is present in EXPORT_COLUMNS.
        
        Requirements: 3.3
        """
        columns = ExportManager.EXPORT_COLUMNS
        headers = [col[0] for col in columns]
        assert "Slop/HTslop" in headers, "Expected 'Slop/HTslop' column header in EXPORT_COLUMNS"
    
    def test_slop_maps_to_kbanc(self):
        """Verify 'Slop' column maps to 'kbanc' attribute."""
        columns = ExportManager.EXPORT_COLUMNS
        slop_mapping = None
        for header, attr in columns:
            if header == "Slop":
                slop_mapping = attr
                break
        assert slop_mapping == "kbanc", \
            f"Expected 'Slop' to map to 'kbanc', got: {slop_mapping}"
    
    def test_htslop_maps_to_addk(self):
        """Verify 'HTslop' column maps to 'addk' attribute."""
        columns = ExportManager.EXPORT_COLUMNS
        htslop_mapping = None
        for header, attr in columns:
            if header == "HTslop":
                htslop_mapping = attr
                break
        assert htslop_mapping == "addk", \
            f"Expected 'HTslop' to map to 'addk', got: {htslop_mapping}"
    
    def test_slop_htslop_ratio_maps_to_k_addk_ratio(self):
        """Verify 'Slop/HTslop' column maps to 'k_addk_ratio' attribute."""
        columns = ExportManager.EXPORT_COLUMNS
        ratio_mapping = None
        for header, attr in columns:
            if header == "Slop/HTslop":
                ratio_mapping = attr
                break
        assert ratio_mapping == "k_addk_ratio", \
            f"Expected 'Slop/HTslop' to map to 'k_addk_ratio', got: {ratio_mapping}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
