# 🏏 CricRank
## Cricket Player Statistics Sorting and Analysis System

CricRank is a Python and Streamlit application for sorting and analysing **real men's and women's cricket match statistics** using Data Structures and Algorithms.

### Features
- Men's and women's IPL/WPL and international datasets where available
- Test, ODI, T20I and ICC World Cup match data
- Batting, bowling and fielding leaderboards
- Player search, filtering and comparison
- Six custom sorting algorithms: Bubble, Selection, Insertion, Merge, Quick and Heap
- Linear-style filtering and binary search for exact player-name lookup
- Algorithm comparison using execution time and comparison counts
- CSV export of filtered results

### Data source and integrity
Match-level data is downloaded on demand from [Cricsheet](https://cricsheet.org/downloads/) and aggregated into player statistics. The app does **not** generate demo players or invented match statistics. The available coverage differs by gender and format. Cricsheet's JSON format is documented at https://cricsheet.org/format/json/.

CricRank calculates statistics from the deliveries available in the selected Cricsheet matches. It is not a complete official career database. Player roles, awards, championship titles, Orange/Purple Caps, and some scorecard fields are not consistently included in ball-by-ball files, so the application does not fabricate them.

### Data structures and algorithms
- Python lists and dictionaries for match/player processing
- Grouped tabular records for player statistics
- Six custom sorting algorithms implemented in `algorithms.py`

### Academic project
**Subject:** Data Structures  
**Language:** Python  
**Interface:** Streamlit  
**Domain:** Cricket analytics
