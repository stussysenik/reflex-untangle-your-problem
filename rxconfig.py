import reflex as rx

# Register the app's custom fonts + the `insight` design token as real Tailwind
# utilities so `font-typewriter`, `bg-insight`, `hover:bg-insight`, `border-insight`
# all resolve. Mirrors the UnoCSS theme from the original React app.
tailwind_config = {
    "theme": {
        "extend": {
            "fontFamily": {
                "mono": ["Space Mono", "Courier New", "monospace"],
                "sans": ["Helvetica Neue", "Helvetica", "Arial", "sans-serif"],
                "serif": ["Georgia", "Cambria", "serif"],
                "hand": ["Shadows Into Light", "cursive"],
                "typewriter": ["Special Elite", "monospace"],
                "rubik-spray": ["Rubik Spray Paint", "system-ui"],
            },
            "colors": {"insight": "#CCFF00"},
        }
    }
}

config = rx.Config(
    app_name="reflex_untangle_your_problem",
    plugins=[
        rx.plugins.SitemapPlugin(),
        rx.plugins.TailwindV4Plugin(config=tailwind_config),
    ],
)
