# Changelog

All notable changes to the Stock and Crypto Automated Analysis Tool will be documented in this file.

## [Unreleased]

### Changed
- Renamed the technical "Base Price" concept to "Early Entry" across logic and UI.
- Exposed mid-entry (MA50) and deep-entry (MA200) ratios in forecast data for richer reversion context.
- Forecast display now uses explicit "bias" field (Bullish/Bearish/Neutral) derived from predicted_price vs current_price comparison.
- Refactored the Flet UI into dedicated view/component/handler modules and wrapped the main app inside `MainAppModule` for easier consolidation.
- Extracted a reusable `AnalysisHandler` to orchestrate data loading and chart updates, and added shutdown-safe guards for background tasks.
- Updated technical moving-average colors so MA50 (blue) and MA200 (red) are visually distinct.
- Suppressed noisy asyncio executor-shutdown warnings that appeared when closing the application.
- Removed the need for Chrome during Plotly chart export; the app now uses Kaleido directly with a built-in fallback image.

## [2.0.0] - 2024-12-19

### Added
- Complete packaging solution with automated build process
- One-click Windows executable creation (`BUILD_EXE.bat`)
- Professional setup.py configuration
- Comprehensive requirements.txt with all dependencies
- Automated build script (`build_exe.py`) with error handling
- User-friendly README with installation instructions
- Quick launcher script (`RUN_APP.bat`)
- Proper .gitignore for version control
- PyInstaller spec file for optimized executable creation
- Build information tracking

### Enhanced
- Improved main entry point with error handling
- Better error messages and user feedback
- Professional project structure
- Standalone executable creation (no Python required for end users)

### Technical Improvements
- Automated dependency management
- Cross-platform compatibility considerations
- Professional packaging standards
- Version control setup
- Build process automation

## [1.0.0] - Previous Version

### Features
- Comprehensive stock and crypto analysis
- Technical and fundamental analysis
- Interactive charts with moving averages
- Social sentiment analysis
- Options chain evaluation
- Earnings calendar integration
- Support/resistance levels and RSI analysis
