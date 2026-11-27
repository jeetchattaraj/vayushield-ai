"""Accessibility utilities and WCAG 2.1 AA/AAA styles for VayuShield AI."""

from html import escape


def get_accessibility_css(high_contrast: bool = False, large_text: bool = False) -> str:
    """Return WCAG-compliant CSS including keyboard focus rings, skip link, and display modes.

    Args:
        high_contrast: Enables WCAG AAA high-contrast colors for visually impaired users.
        large_text: Increases base typography size for improved readability.

    Returns:
        A string containing a <style> block ready for Streamlit markdown injection.
    """
    font_size = "19px" if large_text else "16px"
    heading_scale = "1.15" if large_text else "1.0"

    high_contrast_rules = ""
    if high_contrast:
        high_contrast_rules = """
        .stApp, [data-testid="stSidebar"] {
            background-color: #000000 !important;
            color: #FFFFFF !important;
        }
        p, li, label, span, div, h1, h2, h3, h4 {
            color: #FFFFFF !important;
        }
        button, [data-testid="stBaseButton-secondary"], [data-testid="stBaseButton-primary"] {
            border: 2px solid #FFBF00 !important;
            background-color: #111111 !important;
            color: #FFFFFF !important;
        }
        a {
            color: #FFD700 !important;
            text-decoration: underline !important;
        }
        """

    return f"""
    <style>
        /* Base accessible typography */
        html, body, .stApp {{
            font-size: {font_size};
            line-height: 1.6;
        }}
        h1, h2, h3 {{
            line-height: 1.3;
            transform: scale({heading_scale});
            transform-origin: left center;
        }}

        /* Skip to main content link for keyboard and screen reader users */
        .skip-link {{
            position: absolute;
            top: -50px;
            left: 12px;
            background: #FFBF00;
            color: #000000 !important;
            padding: 8px 14px;
            font-weight: 700;
            border-radius: 6px;
            z-index: 9999;
            text-decoration: none;
        }}
        .skip-link:focus {{
            top: 12px;
        }}

        /* High-visibility keyboard focus indicators (WCAG 2.4.7) */
        button:focus-visible,
        input:focus-visible,
        select:focus-visible,
        textarea:focus-visible,
        a:focus-visible,
        [tabindex]:focus-visible {{
            outline: 3px solid #FFBF00 !important;
            outline-offset: 2px !important;
        }}

        /* Respect user reduced-motion preferences */
        @media (prefers-reduced-motion: reduce) {{
            *, *::before, *::after {{
                animation-duration: 0.01ms !important;
                transition-duration: 0.01ms !important;
                scroll-behavior: auto !important;
            }}
        }}

        /* Screen-reader-only utility class */
        .sr-only {{
            position: absolute;
            width: 1px;
            height: 1px;
            padding: 0;
            margin: -1px;
            overflow: hidden;
            clip: rect(0, 0, 0, 0);
            white-space: nowrap;
            border: 0;
        }}

        {high_contrast_rules}
    </style>
    """


def render_skip_link_html() -> str:
    """Return semantic HTML for the keyboard skip-to-content navigation link."""
    return '<a href="#main-content" class="skip-link">Skip to main content</a>'


def render_main_landmark_html() -> str:
    """Return the main landmark anchor for screen readers and keyboard navigation."""
    return '<div id="main-content" role="main" tabindex="-1" aria-label="VayuShield AI Main Content"></div>'


def render_aria_status(label: str, message: str, level: str = "polite") -> str:
    """Wrap dynamic status text in an accessible ARIA live region.

    Args:
        label: Accessible region label for screen readers.
        message: The status message to announce.
        level: ARIA live politeness level ('polite' or 'assertive').

    Returns:
        Sanitized HTML string with role='status' and aria-live attributes.
    """
    safe_label = escape(label)
    safe_message = escape(message)
    return (
        f'<div role="status" aria-live="{level}" aria-label="{safe_label}" '
        f'style="padding: 12px 16px; border-left: 4px solid #3B82F6; '
        f'background: rgba(59, 130, 246, 0.12); border-radius: 6px; margin: 10px 0;">'
        f'<strong>{safe_label}:</strong> {safe_message}</div>'
    )