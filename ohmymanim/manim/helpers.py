"""Manim helpers for anti-overlapping and color safety."""

from typing import Dict, List


# Basic colors that are always available
SAFE_COLORS = [
    "WHITE", "BLACK", "RED", "GREEN", "BLUE",
    "YELLOW", "PURPLE", "ORANGE", "PINK", "GRAY"
]

# Forbidden color variants
FORBIDDEN_COLORS = [
    "RED_A", "RED_B", "RED_C", "RED_D",
    "BLUE_A", "BLUE_B", "BLUE_C", "BLUE_D",
    "ORANGE_A", "ORANGE_B", "ORANGE_C", "ORANGE_D",
]


class AntiOverlapHelper:
    """Helper for preventing overlapping elements in Manim."""
    
    @staticmethod
    def get_text_placement_prompt() -> str:
        """Get prompt for text placement rules."""
        return """
CRITICAL ANTI-OVERLAPPING RULES:
1. ALWAYS use FadeOut() to remove old elements BEFORE showing new ones
2. Position elements in DIFFERENT places (UP, DOWN, LEFT, RIGHT)
3. Use .to_edge(UP/DOWN) with buffer for positioning
4. Keep maximum 2-3 text elements on screen at once
5. Use self.clear() when needed to clear all elements
"""
    
    @staticmethod
    def get_width_rules_prompt() -> str:
        """Get prompt for text width rules."""
        return """
TEXT WIDTH RULES:
1. For text > 80 chars: Use Paragraph() with width=11
2. For short text: Use Text() with font_size=24-48
3. Use line_spacing in Paragraph for readability
"""


class ColorHelper:
    """Helper for color safety in Manim."""
    
    @staticmethod
    def get_color_prompt() -> str:
        """Get prompt for color usage rules."""
        return f"""
COLOR USAGE RULES:
1. ONLY use these basic colors: {', '.join(SAFE_COLORS)}
2. FORBIDDEN: Color variants like {', '.join(FORBIDDEN_COLORS[:5])}, etc.
3. For custom colors, use hex: color="#FF5733"
4. Example: Circle(color=RED), Text("Hello", color=BLUE)
"""
    
    @staticmethod
    def is_safe_color(color: str) -> bool:
        """Check if a color is safe to use.
        
        Args:
            color: Color name
            
        Returns:
            True if safe
        """
        color_upper = color.upper()
        
        # Check if it's a basic safe color
        if color_upper in SAFE_COLORS:
            return True
        
        # Check if it's a forbidden variant
        for forbidden in FORBIDDEN_COLORS:
            if forbidden in color_upper:
                return False
        
        # Check if it's a hex color
        if color.startswith("#"):
            return True
        
        return True  # Allow unknown (might be custom)
    
    @staticmethod
    def get_default_colors() -> Dict[str, str]:
        """Get default color scheme."""
        return {
            "background": "#1a1a2e",
            "text": "#FFFFFF",
            "accent": "#4a90d9",
            "secondary": "#6a6a8e"
        }
