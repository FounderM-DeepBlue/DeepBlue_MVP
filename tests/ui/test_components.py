"""
Tests for UI components.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
import flet as ft

from src.ui.components.fundamental_card import FundamentalCard


class TestFundamentalCard:
    """Test FundamentalCard component."""
    
    def test_fundamental_card_initialization(self, mock_flet_page):
        """Test FundamentalCard initialization."""
        mock_card = Mock()
        mock_card.content = Mock()
        mock_card.content.content = Mock()
        mock_card.content.content.controls = [Mock(), Mock(), Mock()]
        
        card = FundamentalCard(mock_flet_page, mock_card)
        
        assert card.page == mock_flet_page
        assert card.card == mock_card
    
    def test_fundamental_card_update_with_data(self, mock_flet_page):
        """Test updating card with valid data."""
        mock_card = Mock()
        mock_container = Mock()
        mock_column = Mock()
        mock_column.controls = [Mock(), Mock(), mock_container]
        mock_card.content = Mock()
        mock_card.content.content = mock_column
        
        card = FundamentalCard(mock_flet_page, mock_card)
        
        fundamental_data = {
            'profit_margin': 0.25,
            'operating_margin': 0.20
        }
        fundamental_score = {
            'overall_score': 'PASS',
            'score_breakdown': '5/5',
            'pillars': {
                'profitability': {'status': True, 'details': 'Test'},
                'growth': {'status': True, 'details': 'Test'}
            }
        }
        
        card.update(fundamental_data, fundamental_score, earnings_date='2024-01-25')
        
        # Should update the page
        mock_flet_page.update.assert_called()
    
    def test_fundamental_card_update_no_data(self, mock_flet_page):
        """Test updating card with no data."""
        mock_card = Mock()
        mock_container = Mock()
        mock_column = Mock()
        mock_column.controls = [Mock(), Mock(), mock_container]
        mock_card.content = Mock()
        mock_card.content.content = mock_column
        
        card = FundamentalCard(mock_flet_page, mock_card)
        
        card.update(None, None)
        
        # Should still update the page
        mock_flet_page.update.assert_called()
    
    def test_fundamental_card_update_no_card(self, mock_flet_page):
        """Test updating when card is not initialized."""
        card = FundamentalCard(mock_flet_page, None)
        
        card.update({}, {})
        
        # Should not raise error
        # Page update may or may not be called
    
    def test_fundamental_card_body_container_creation(self, mock_flet_page):
        """Test body container creation when missing."""
        mock_card = Mock()
        mock_column = Mock()
        mock_column.controls = [Mock(), Mock()]  # Only 2 controls
        mock_card.content = Mock()
        mock_card.content.content = mock_column
        
        card = FundamentalCard(mock_flet_page, mock_card)
        
        # Should create body container
        body = card._body_container()
        
        assert body is not None
        assert len(mock_column.controls) == 3
    
    def test_fundamental_card_update_pillar_display(self, mock_flet_page):
        """Test that pillars are displayed correctly."""
        mock_card = Mock()
        mock_container = Mock()
        mock_column = Mock()
        mock_column.controls = [Mock(), Mock(), mock_container]
        mock_card.content = Mock()
        mock_card.content.content = mock_column
        
        card = FundamentalCard(mock_flet_page, mock_card)
        
        fundamental_score = {
            'overall_score': 'PASS',
            'score_breakdown': '4/5',
            'pillars': {
                'profitability': {'status': True, 'details': 'Pass'},
                'growth': {'status': False, 'details': 'Fail'}
            }
        }
        
        card.update({}, fundamental_score)
        
        # Should update successfully
        mock_flet_page.update.assert_called()

