# Stock & Crypto Analyzer - Deployment Guide

## Overview

This guide covers the complete deployment process for the Stock & Crypto Analyzer application, including build procedures, testing, and distribution.

## Build Process

### Prerequisites

- Python 3.8+ installed
- All dependencies installed (`pip install -r requirements.txt`)
- Windows 10/11 for Windows builds
- No Google Chrome installation required (Plotly image export now uses built-in Kaleido engine)

### Building the Executable

#### Simple Build (Recommended for Development)

```bash
python scripts/build_simple.py
```

This creates a basic executable with:
- ✅ Runtime protection enabled
- ✅ Basic encryption
- ✅ All core functionality
- ❌ Code obfuscation (disabled)

#### Protected Build (Production)

```bash
python scripts/build_protected.py
```

This creates a fully protected executable with:
- ✅ Runtime protection enabled
- ✅ Full encryption
- ✅ Code obfuscation
- ✅ Anti-tampering measures

### Build Output

The build process creates:
- `dist/StockCryptoAnalyzer/` - Main distribution directory
- `dist/StockCryptoAnalyzer/StockCryptoAnalyzer.exe` - Main executable
- `dist/StockCryptoAnalyzer/_internal/` - Dependencies and libraries
- `dist/StockCryptoAnalyzer/BUILD_INFO.json` - Build metadata

## Testing Checklist

### Pre-Build Testing

- [ ] All imports work correctly
- [ ] Symbol validation functions properly
- [ ] Data validation works
- [ ] Protection mechanisms are active
- [ ] Encryption/decryption works
- [ ] Runtime guard starts and stops correctly

### Post-Build Testing

- [ ] Executable starts without errors
- [ ] UI renders correctly
- [ ] Stock symbol analysis works
- [ ] Chart fallback image shows if Plotly export fails (no Chrome required)
- [ ] Fundamental analysis displays
- [ ] Options analysis displays
- [ ] Error handling works for invalid inputs
- [ ] Application closes cleanly

### Performance Testing

- [ ] Startup time < 5 seconds
- [ ] Chart generation < 3 seconds
- [ ] Memory usage < 500MB
- [ ] No memory leaks during extended use

## Security Features

### Runtime Protection

The application includes several security measures:

1. **Runtime Guard**: Monitors for debugging attempts and tampering
2. **Algorithm Protection**: Protects sensitive financial algorithms
3. **Input Validation**: Validates all user inputs
4. **Error Handling**: Comprehensive error handling and logging

### Encryption

- Configuration files are encrypted
- API endpoints are protected
- Sensitive data is obfuscated

## Distribution

### File Structure

```
StockCryptoAnalyzer-v2.0.0/
├── StockCryptoAnalyzer.exe
├── _internal/                 # Dependencies
├── BUILD_INFO.json          # Build metadata
├── README.txt               # Quick start guide
└── LICENSE.txt             # License information
```

### System Requirements

- Windows 10/11 (64-bit)
- 4GB RAM minimum
- 500MB free disk space
- Internet connection for data fetching

### Installation

1. Download the distribution package
2. Extract to desired location
3. Run `StockCryptoAnalyzer.exe`
4. No additional installation required

## Troubleshooting

### Common Issues

#### Application Won't Start

1. Check Windows Defender/Antivirus settings
2. Ensure all files are extracted
3. Run as administrator if needed
4. Check system requirements

#### Performance Issues

1. Close other applications
2. Check available memory
3. Ensure stable internet connection
4. Restart the application

#### Data Fetching Errors

1. Check internet connection
2. Verify symbol format (e.g., "AAPL", "BTC-USD")
3. Try different symbols
4. Check Yahoo Finance availability

#### Chart Export Issues
- No Chrome needed. If Plotly export fails, the app now logs the error and displays a placeholder chart image. Verify `kaleido` is installed or reinstall dependencies.

### Log Files

Log files are created in the `logs/` directory:
- `stock_analyzer.log` - Main application log
- Error details and debugging information

## Version History

### v2.0.0 (Current)
- Enhanced security features
- Improved error handling
- Better performance
- Comprehensive logging
- Runtime protection

### v1.0.0 (Previous)
- Basic functionality
- Simple UI
- Limited error handling

## Support

For issues and support:
1. Check the troubleshooting section
2. Review log files for errors
3. Ensure system requirements are met
4. Contact support with detailed error information

## Legal Notice

This application is provided for educational and informational purposes only. It is not intended as financial advice. Users should conduct their own research before making investment decisions.

## License

MIT License - see LICENSE.txt for details.
