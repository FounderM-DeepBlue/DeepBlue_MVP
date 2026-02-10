# UI Description for UX Designer

## Overview
**Stock & Crypto Automated Analysis** is a desktop application built with **Flet** (Python GUI framework) that provides comprehensive financial analysis for stocks and cryptocurrencies. The application follows a three-view architecture: Input → Loading → Results.

---

## Application Window Configuration

- **Title**: "Stock & Crypto Automated Analysis"
- **Default Size**: 1400px × 900px (resizable)
- **Theme**: Light mode
- **Background Color**: `GREY_50` (light gray)
- **Font Family**: Segoe UI (primary), Roboto Mono (for code/monospace)
- **Padding**: 20px
- **Scroll Mode**: Auto (enables scrolling when content exceeds viewport)

---

## View Architecture

The application has three distinct views that users navigate through:

### 1. **Input View** (Initial Screen)

**Purpose**: User enters a stock or cryptocurrency symbol to analyze.

**Layout**:
- Centered vertical layout with generous spacing
- **Title**: "Stock & Crypto Automated Analysis"
  - Size: 32px, Bold
  - Color: `BLUE_800` (dark blue)
  - Centered alignment

- **Subtitle**: "Comprehensive analysis with fundamentals, options, and technical indicators"
  - Size: 16px
  - Color: `GREY_600`
  - Centered alignment

- **Input Field** (TextField):
  - Label: "Stock/Crypto Symbol"
  - Hint text: "e.g., AAPL, BTC-USD, ETH-USD"
  - Prefix icon: Search icon
  - Width: 400px
  - Text size: 16px
  - Border: Outline style
  - Supports Enter key submission

- **Analyze Button** (ElevatedButton):
  - Text: "Analyze Stock"
  - Icon: Analytics icon
  - Background: `BLUE_600`
  - Text color: White
  - Clickable to trigger analysis

- **Helper Text**: "Enter a stock or crypto symbol to get started"
  - Size: 14px
  - Color: `GREY_500`
  - Centered

**User Interaction**:
- User types symbol in text field
- Can press Enter or click "Analyze Stock" button
- Application validates symbol and transitions to Loading view

---

### 2. **Loading View** (Transition Screen)

**Purpose**: Shows progress while fetching and analyzing data.

**Layout**:
- Centered vertical layout
- **Back Button** (IconButton):
  - Icon: Arrow back
  - Tooltip: "Cancel and return to search"
  - Positioned at top-left
  - Allows user to cancel and return to input screen

- **Progress Ring**:
  - Size: 50px × 50px
  - Stroke width: 4px
  - Color: `BLUE_600`
  - Centered

- **Symbol Title**: "Analyzing {SYMBOL}..."
  - Size: 24px, Bold
  - Color: `BLUE_800`
  - Centered

- **Loading Status Text**:
  - Size: 14px
  - Color: `BLUE_600`
  - Animated messages that cycle through:
    1. "🔄 Loading price data..."
    2. "📊 Fetching fundamentals..."
    3. "📈 Analyzing options chain..."
    4. "🔍 Calculating technical indicators..."
    5. "📋 Generating analysis report..."
  - Updates every 1.5 seconds

**User Interaction**:
- User can click back button to cancel and return to input
- Loading messages animate automatically
- Transitions to Results view when analysis completes

---

### 3. **Results View** (Main Analysis Screen)

**Purpose**: Displays comprehensive analysis results with interactive charts and data.

**Layout Structure** (Top to Bottom):

#### **Header Section**
- **Container** with light blue background (`BLUE_50`), rounded corners (10px), padding 20px
- **Row Layout**:
  - **Back Button** (IconButton): Arrow back icon, tooltip "Back to search"
  - **Title**: "Analysis Results: {SYMBOL}"
    - Size: 24px, Bold
    - Color: `BLUE_800`
    - Expands to fill available space
  - **Spacer**: 48px width (balances layout)

#### **Chart Controls Card**
- **Card Component** with white background, padding 20px
- **Content**:
  - **Title**: "Chart Controls" (16px, Bold)
  - **Timeframe Row**:
    - Label: "Timeframe:"
    - **Dropdown**:
      - Options: "1 Day", "5 Days", "1 Month", "3 Months", "6 Months", "1 Year", "2 Years", "5 Years", "Max"
      - Default: "2 Years"
      - Width: 150px
      - Triggers chart update on change
    - **Update Button**:
      - Text: "Update Chart"
      - Icon: Refresh
      - Background: `BLUE_600`, White text
      - Triggers chart refresh
  - **Moving Averages Section**:
    - Title: "Moving Averages:" (14px, Bold)
    - **Checkboxes Row**: 9 checkboxes for MA periods
      - Periods: 10, 20, 30, 50, 72, 100, 200, 400, 420
      - Default checked: 50 and 200
      - Each labeled as "{period} MA"
      - Color-coded (see Color Scheme section)

#### **Analysis Card** (Three-Panel Layout)
- **Card Component** with title "Stock Analysis, Fundamentals & Options" (18px, Bold)
- **ResponsiveRow Layout** (3 columns on large screens, stacks on smaller):

  **Panel 1: Basic Information Card**
  - **Title**: "📊 Basic Information" (18px, Bold, `BLUE_800`)
  - **Divider** (2px height)
  - **Content**: Displays:
    - Symbol
    - Company Name
    - Sector
    - Industry
    - Market Cap (formatted with commas)
    - P/E Ratio
    - 52-Week High
    - 52-Week Low
  - Text: 14px, `GREY_700`

  **Panel 2: Fundamental Analysis Card**
  - **Title**: "💰 Fundamental Analysis" (18px, Bold, `BLUE_800`)
  - **Divider** (2px height)
  - **Content** (ResponsiveRow with 2 columns):
    - **Left Column - Pillars**:
      - Overall Score: "PASS" or "FAIL" (16px, Bold, Green/Red)
      - Score breakdown text
      - Divider
      - Pillar status list with checkmarks:
        - ✅/❌ for each pillar (Profitability, Growth, etc.)
        - Status color: Green for pass, Red for fail
        - Details text (12px)
    - **Right Column - Metrics**:
      - Profit Margin: ✅/❌ with percentage (14px, Bold, Green)
      - Operating Margin: ✅/❌ with percentage (14px, Bold, Blue)
      - Upcoming Earnings date (14px, Purple)
  - Scrollable columns with adaptive scrolling

  **Panel 3: Options Chain Card**
  - **Title**: "📈 Options Chain" (18px, Bold, `BLUE_800`)
  - **Divider** (2px height)
  - **Content**:
    - **Forecast Row** (if available):
      - Displays: Current Price, Forecast Price, Change %, Confidence %, Bias
      - Color-coded values (Green for positive, Red for negative)
      - Loading indicator if forecast is calculating
    - **Price Range**: Strike range information (14px, Blue)
    - **Helper Text**: "(Range represents available strike prices)" (12px, Grey, Italic)
    - **Divider**
    - **LEAPS Section**:
      - Title: "🎯 LEAPS (Long-term Options)" (16px, Bold, `BLUE_800`)
      - **Options Table**:
        - **Header Row** (Bold, 10px):
          - Strike | Bid | Ask | Open Interest | Volume/Day | Spread % | Grade | Expiry Date
        - **Data Rows**:
          - Strike price (Bold, Green if ≤ current price, Blue otherwise)
          - Bid/Ask prices (Blue/Green)
          - Open Interest (Blue, comma-formatted)
          - Volume (Green, comma-formatted)
          - Spread % (Orange)
          - Grade (Purple, Bold): A, A-, B+, B, B-
          - Expiry Date (Grey)
        - Scrollable table with white background, rounded corners, border
        - Sorted by grade (A tier first)

#### **Technical Analysis Chart Card**
- **Card Component** with title "Technical Analysis Chart" (18px, Bold)
- **Content**:
  - **Chart Image**:
    - Plotly-generated chart rendered as base64 image
    - Displays candlestick chart with:
      - Price candles (green/red)
      - Volume bars (colored by price direction)
      - Moving averages (color-coded lines)
      - Support/Resistance levels (horizontal lines)
      - Entry price markers (Early, Mid, Deep)
      - RSI subplot
    - Height: 400px minimum, expands
  - **Chart Legend** (side panel or below):
    - Container with light gray background (`GREY_50`), rounded corners, border
    - **Legend Items**:
      - Current Price (Black line, Bold)
      - RSI (14) value (Purple line)
      - Moving Averages (color-coded, shows value)
      - Support level (Green line)
      - Resistance level (Red line)
      - Early Entry price (Orange line)
      - Mid Entry price (Blue line)
      - Deep Entry price (Teal line)
      - Volume indicators (Light green/light coral)

---

## Color Scheme

### Primary Colors
- **Blue Palette**:
  - `BLUE_800`: Headers, titles (dark blue)
  - `BLUE_700`: Secondary text, data values
  - `BLUE_600`: Buttons, progress indicators
  - `BLUE_50`: Header background (light blue)

### Status Colors
- **Green** (`GREEN_600`, `GREEN_700`): Positive values, pass status, profit indicators
- **Red** (`RED_600`, `RED_700`): Negative values, fail status, loss indicators
- **Orange** (`ORANGE_600`, `ORANGE_700`): Warnings, loading states, spread indicators
- **Purple** (`PURPLE_700`): Special metrics (earnings, grades, RSI)

### Neutral Colors
- **Grey Scale**:
  - `GREY_800`: Dark text
  - `GREY_700`: Body text
  - `GREY_600`: Secondary text, hints
  - `GREY_500`: Helper text
  - `GREY_50`: Background, card backgrounds
  - `GREY_300`: Borders, dividers

### Moving Average Colors
Each moving average period has a unique color:
- **10 MA**: `#FF6B6B` (Red)
- **20 MA**: `#4ECDC4` (Teal)
- **30 MA**: `#45B7D1` (Blue)
- **50 MA**: `#1F77B4` (Bold Blue) - Default visible
- **72 MA**: `#FFEAA7` (Yellow)
- **100 MA**: `#DDA0DD` (Plum)
- **200 MA**: `#D62728` (Bold Red) - Default visible
- **400 MA**: `#F7DC6F` (Light Yellow)
- **420 MA**: `#FF9FF3` (Pink)

---

## Interactive Elements

### Buttons
1. **Analyze Stock** (ElevatedButton):
   - Primary action button
   - Blue background, white text
   - Icon: Analytics
   - Triggers analysis workflow

2. **Update Chart** (ElevatedButton):
   - Secondary action button
   - Blue background, white text
   - Icon: Refresh
   - Updates chart with current settings

3. **Back/Arrow Buttons** (IconButton):
   - Navigation buttons
   - Arrow back icon
   - Tooltips for context
   - Returns to previous view

### Input Fields
1. **Symbol TextField**:
   - Text input with validation
   - Supports Enter key submission
   - Search icon prefix
   - Outline border style

2. **Timeframe Dropdown**:
   - Select from 9 timeframes
   - Auto-updates chart on change
   - 150px width

### Checkboxes
- **Moving Average Checkboxes**:
  - 9 checkboxes for MA periods
  - Toggle visibility of MA lines on chart
  - Default: 50 and 200 checked
  - Color-coded labels

### Cards
- All major sections use Card components
- White background
- Padding: 20px
- Rounded corners
- Subtle elevation/shadow

---

## User Flow

1. **Start**: Application opens to Input View
2. **Enter Symbol**: User types symbol (e.g., "AAPL", "BTC-USD")
3. **Trigger Analysis**: User clicks "Analyze Stock" or presses Enter
4. **Loading**: Application transitions to Loading View
   - Shows animated progress messages
   - User can cancel via back button
5. **Results**: Application transitions to Results View
   - Displays all analysis data
   - Chart loads with default settings (2 Years, MA 50/200)
6. **Interact**: User can:
   - Change timeframe via dropdown
   - Toggle moving averages via checkboxes
   - Click "Update Chart" to refresh
   - Navigate back to search new symbol
7. **New Analysis**: User clicks back button to return to Input View

---

## Responsive Behavior

- **ResponsiveRow**: Used for three-panel layout
  - Large screens (lg): 3 columns side-by-side
  - Medium screens (md): 2 columns
  - Small screens (xs): 1 column (stacked)
- **Scrollable Content**: Columns and tables scroll when content exceeds container
- **Window Resizing**: Application window is resizable, content adapts

---

## Error Handling UI

- **Error Messages**: Displayed via SnackBar (red background)
- **Missing Data**: Shows placeholder text in cards (orange/grey)
- **Loading States**: Progress indicators and "Loading..." text
- **Validation**: Input field validates symbol format

---

## Accessibility Considerations

- **Tooltips**: Navigation buttons have descriptive tooltips
- **Icons**: Visual icons accompany text labels
- **Color Contrast**: High contrast text colors for readability
- **Font Sizes**: Minimum 10px for table data, 12-14px for body text
- **Keyboard Support**: Enter key submits forms

---

## Technical Notes for Designers

- **Framework**: Flet (Python GUI framework, similar to Flutter)
- **Charting**: Plotly (rendered as base64 images)
- **Layout System**: Column/Row/Container-based layout
- **State Management**: View-based state (input/loading/results)
- **Caching**: Charts cached for 60 seconds, data cached for 5 minutes
- **Performance**: Charts and data are cached to improve responsiveness

---

## Design Patterns Used

1. **Card-Based Layout**: Information grouped in cards
2. **Progressive Disclosure**: Data loads progressively (basic → fundamental → options)
3. **Visual Hierarchy**: Bold titles, color-coded status indicators
4. **Feedback**: Loading states, progress indicators, status colors
5. **Consistency**: Uniform spacing (10px, 20px), consistent color usage
6. **Responsive Design**: Adapts to different screen sizes

---

## Potential UX Improvements (Observations)

1. **Input View**: Could benefit from recent searches or favorites
2. **Loading View**: Could show estimated time or progress percentage
3. **Results View**: Could add export/share functionality
4. **Chart**: Could add zoom/pan interactions (currently static image)
5. **Navigation**: Could add breadcrumbs or tab navigation
6. **Mobile**: Currently desktop-only, could be adapted for mobile

---

*Last Updated: Based on codebase analysis of src/ui/ directory*
