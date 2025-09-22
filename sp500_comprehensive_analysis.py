import pandas as pd
import yfinance as yf
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

def analyze_sp500_returns(create_excel=True, show_console=True):
    """
    Comprehensive S&P 500 analysis with both console output and Excel export options
    
    Parameters:
    create_excel (bool): Whether to create Excel file
    show_console (bool): Whether to show detailed console output
    """
    
    # Fetch S&P 500 data from earliest available date to present
    if show_console:
        print("Fetching S&P 500 historical data from earliest available date...")
    
    try:
        sp500 = yf.download('^GSPC', start='1900-01-01', end=datetime.now().strftime('%Y-%m-%d'))
    except Exception as e:
        print(f"Error downloading data: {e}")
        # Try alternative ticker
        try:
            sp500 = yf.download('SPY', start='1900-01-01', end=datetime.now().strftime('%Y-%m-%d'))
        except Exception as e2:
            print(f"Error with SPY: {e2}")
            return None
    
    # Use close prices - handle MultiIndex columns
    if isinstance(sp500.columns, pd.MultiIndex):
        prices = sp500[('Close', '^GSPC')].dropna()
    else:
        prices = sp500['Close'].dropna()
    
    if show_console:
        print(f"Data range: {prices.index[0].strftime('%Y-%m-%d')} to {prices.index[-1].strftime('%Y-%m-%d')}")
        print(f"Total trading days: {len(prices)}")
    
    # Determine the earliest year we have data for
    earliest_year = prices.index[0].year
    if show_console:
        print(f"Earliest year with data: {earliest_year}")
    
    # Initialize results
    results = []
    
    # Analyze each year from earliest available year onwards
    for year in range(earliest_year, datetime.now().year + 1):
        try:
            # Get all trading days in January for this year
            jan_prices = prices[(prices.index.year == year) & (prices.index.month == 1)]
            if len(jan_prices) == 0:
                continue
            
            # Get all trading days in June for this year
            june_prices = prices[(prices.index.year == year) & (prices.index.month == 6)]
            
            # Get all trading days in December for this year
            dec_prices = prices[(prices.index.year == year) & (prices.index.month == 12)]
            
            # Find the best period from any day in Jan to any day in June that gives ~5% return
            best_match = None
            best_diff = float('inf')
            
            # Try all combinations of January start dates and June end dates
            for jan_date in jan_prices.index:
                jan_price = jan_prices.loc[jan_date]
                
                for june_date in june_prices.index:
                    june_price = june_prices.loc[june_date]
                    period_return = (june_price - jan_price) / jan_price * 100
                    
                    # Check if this period return is between 4.5% and 5.5%
                    if 4.5 <= period_return <= 5.5:
                        diff_from_5 = abs(period_return - 5.0)
                        if diff_from_5 < best_diff:
                            best_diff = diff_from_5
                            best_match = {
                                'start_date': jan_date,
                                'end_date': june_date,
                                'period_return': period_return,
                                'is_target': True
                            }
            
            # If no match found with target return, find the best alternative
            if best_match is None:
                # Use first day of January and last day of June as default
                jan_1_price = jan_prices.iloc[0]
                june_30_candidates = prices[(prices.index.year == year) & (prices.index.month <= 6)]
                if len(june_30_candidates) > 0:
                    june_30_price = june_30_candidates.iloc[-1]
                    june_30_return = (june_30_price - jan_1_price) / jan_1_price * 100
                    best_match = {
                        'start_date': jan_prices.index[0],
                        'end_date': june_30_candidates.index[-1],
                        'period_return': june_30_return,
                        'is_target': 4.5 <= june_30_return <= 5.5
                    }
            
            # Calculate the year-end return and second half return using the same dates
            if best_match:
                jan_start_price = jan_prices.loc[best_match['start_date']]
                june_end_price = june_prices.loc[best_match['end_date']]
                
                # Find the most negative return from the chosen January start date to any day in December
                if len(dec_prices) > 0:
                    worst_dec_return = float('inf')
                    worst_dec_date = None
                    
                    for dec_date in dec_prices.index:
                        dec_price = dec_prices.loc[dec_date]
                        dec_return = (dec_price - jan_start_price) / jan_start_price * 100
                        
                        if dec_return < worst_dec_return:
                            worst_dec_return = dec_return
                            worst_dec_date = dec_date
                    
                    full_year_return = worst_dec_return
                    best_dec_date = worst_dec_date
                    
                    # Calculate second half return (from June end to December end)
                    dec_end_price = dec_prices.loc[worst_dec_date]
                    second_half_return = (dec_end_price - june_end_price) / june_end_price * 100
                else:
                    # Use end of year
                    year_end_candidates = prices[prices.index.year == year]
                    if len(year_end_candidates) > 0:
                        year_end_price = year_end_candidates.iloc[-1]
                        full_year_return = (year_end_price - jan_start_price) / jan_start_price * 100
                        best_dec_date = year_end_candidates.index[-1]
                        
                        # Calculate second half return (from June end to year end)
                        second_half_return = (year_end_price - june_end_price) / june_end_price * 100
                    else:
                        continue
                
                is_negative_full_year = full_year_return < 0
                second_half_worse = second_half_return < best_match['period_return']
                is_negative_second_half = second_half_return < 0
                very_strong_second_half = second_half_return > 12.0  # Define very strong as >12%
                
                # Get detailed reasons for Excel export
                if is_negative_second_half:
                    detailed_reason = get_negative_reason(year)
                elif second_half_worse:
                    detailed_reason = get_lower_reason(year)
                elif very_strong_second_half:
                    detailed_reason = get_strong_reason(year)
                else:
                    detailed_reason = get_normal_reason(year)
                
                results.append({
                    'Year': year,
                    'Period_Start_Date': best_match['start_date'].strftime('%Y-%m-%d'),
                    'Period_End_Date': best_match['end_date'].strftime('%Y-%m-%d'),
                    'Period_Return': best_match['period_return'],
                    'Dec_End_Date': best_dec_date.strftime('%Y-%m-%d') if best_dec_date else 'N/A',
                    'Second_Half_Return': second_half_return,
                    'Full_Year_Return': full_year_return,
                    'Target_Period': best_match['is_target'],
                    'Negative_Full_Year': is_negative_full_year,
                    'Second_Half_Worse': second_half_worse,
                    'Negative_Second_Half': is_negative_second_half,
                    'Very_Strong_Second_Half': very_strong_second_half,
                    'Both_Conditions': best_match['is_target'] and second_half_worse,
                    'Target_And_Strong': best_match['is_target'] and very_strong_second_half,
                    'Detailed_Reason': detailed_reason
                })
                
        except Exception as e:
            if show_console:
                print(f"Error processing year {year}: {e}")
            continue
    
    # Convert to DataFrame
    df = pd.DataFrame(results)
    
    # Console Output
    if show_console:
        print_console_analysis(df, earliest_year)
    
    # Excel Output
    if create_excel:
        create_excel_output(df)
    
    return df

def print_console_analysis(df, earliest_year):
    """Print detailed console analysis"""
    
    # Display full table of all years
    print(f"\n=== FULL TABLE: ALL YEARS SINCE {earliest_year} ===")
    print(f"{'Year':<6} {'Period Start':<12} {'Period End':<12} {'1st Half Return':<15} {'2nd Half Return':<15} {'Full Year Return':<16}")
    print("-" * 88)
    
    for _, row in df.iterrows():
        print(f"{int(row['Year']):<6} {row['Period_Start_Date']:<12} {row['Period_End_Date']:<12} {row['Period_Return']:>12.2f}% {row['Second_Half_Return']:>12.2f}% {row['Full_Year_Return']:>14.2f}%")
    
    # Filter for years with period returns between 4.5% and 5.5%
    target_years = df[df['Target_Period'] == True].copy()
    
    print(f"\n=== YEARS WITH PERIOD RETURNS BETWEEN 4.5% AND 5.5% (any day in Jan to any day in June) ===")
    print(f"Years with period returns between 4.5% and 5.5%: {len(target_years)}")
    
    if len(target_years) > 0:
        print(f"\n{'Year':<6} {'Period Start':<12} {'Period End':<12} {'1st Half Return':<15} {'2nd Half Return':<15} {'2nd Half Worse?'}")
        print("-" * 98)
        
        for _, row in target_years.iterrows():
            worse_status = "YES" if row['Second_Half_Worse'] else "NO"
            print(f"{int(row['Year']):<6} {row['Period_Start_Date']:<12} {row['Period_End_Date']:<12} {row['Period_Return']:>12.2f}% {row['Second_Half_Return']:>12.2f}% {worse_status:>13}")
        
        # Count how many had worse second half returns
        second_half_worse_count = len(target_years[target_years['Second_Half_Worse'] == True])
        
        print(f"\n=== FILTERED RESULTS ===")
        print(f"Years meeting BOTH criteria (4.5%-5.5% first half AND second half worse than first half): {second_half_worse_count}")
        
        if second_half_worse_count > 0:
            print(f"\nTable of years meeting both criteria:")
            worse_years = target_years[target_years['Second_Half_Worse'] == True]
            print(f"{'Year':<6} {'Period Start':<12} {'Period End':<12} {'1st Half Return':<15} {'2nd Half Return':<15}")
            print("-" * 82)
            for _, row in worse_years.iterrows():
                print(f"{int(row['Year']):<6} {row['Period_Start_Date']:<12} {row['Period_End_Date']:<12} {row['Period_Return']:>12.2f}% {row['Second_Half_Return']:>12.2f}%")
        else:
            print("No years found meeting both criteria.")
        
        # Add analysis for very strong second half performance
        strong_second_half_count = len(target_years[target_years['Very_Strong_Second_Half'] == True])
        print(f"\n=== YEARS WITH ~5% FIRST HALF AND VERY STRONG SECOND HALF (>12%) ===")
        print(f"Years meeting criteria (4.5%-5.5% first half AND >12% second half): {strong_second_half_count}")
        
        if strong_second_half_count > 0:
            print(f"\nTable of years with ~5% first half and very strong second half:")
            strong_years = target_years[target_years['Very_Strong_Second_Half'] == True]
            print(f"{'Year':<6} {'Period Start':<12} {'Period End':<12} {'1st Half Return':<15} {'2nd Half Return':<15}")
            print("-" * 82)
            for _, row in strong_years.iterrows():
                print(f"{int(row['Year']):<6} {row['Period_Start_Date']:<12} {row['Period_End_Date']:<12} {row['Period_Return']:>12.2f}% {row['Second_Half_Return']:>12.2f}%")
        else:
            print("No years found with ~5% first half and very strong second half.")
    else:
        print("No years found with period returns between 4.5% and 5.5%")
    
    # Count second half worse performance
    second_half_worse_all = df[df['Second_Half_Worse'] == True]
    print(f"\n=== SECOND HALF WORSE THAN FIRST HALF ===")
    print(f"Total years where second half performed worse than first half: {len(second_half_worse_all)}")
    print(f"Percentage of years where second half was worse: {len(second_half_worse_all)/len(df)*100:.1f}%")

def create_excel_output(df):
    """Create Excel file with analysis results"""
    
    # Prepare simplified data for Excel
    excel_data = []
    for _, row in df.iterrows():
        excel_data.append({
            'Year': int(row['Year']),
            'First_Half_%': round(row['Period_Return'], 1),
            'Second_Half_%': round(row['Second_Half_Return'], 1),
            'Full_Year_%': round(row['Full_Year_Return'], 1),
            'Target_5%': 'Yes' if row['Target_Period'] else 'No',
            'Negative_2nd_Half': 'Yes' if row['Negative_Second_Half'] else 'No',
            'Lower_2nd_Half': 'Yes' if row['Second_Half_Worse'] else 'No',
            'Very_Strong_2nd_Half': 'Yes' if row['Very_Strong_Second_Half'] else 'No',
            'Reason': row['Detailed_Reason']
        })
    
    excel_df = pd.DataFrame(excel_data)
    
    # Create Excel file
    filename = '/Users/mfr/Library/CloudStorage/Dropbox/Robyn/Python_Projects/ClaudeCode/SP500_Analysis/SP500_First_vs_Second_Half_Analysis.xlsx'
    with pd.ExcelWriter(filename, engine='openpyxl') as writer:
        excel_df.to_excel(writer, sheet_name='All_Data', index=False)
        
        # Target years only
        target_df = excel_df[excel_df['Target_5%'] == 'Yes'].copy()
        target_df.to_excel(writer, sheet_name='Target_5%_Years', index=False)
        
        # Very strong second half years (with ~5% first half)
        strong_df = excel_df[(excel_df['Target_5%'] == 'Yes') & (excel_df['Very_Strong_2nd_Half'] == 'Yes')].copy()
        strong_df.to_excel(writer, sheet_name='Strong_2nd_Half_Years', index=False)
    
    print(f"\nExcel file updated: SP500_First_vs_Second_Half_Analysis.xlsx")
    print(f"Total years: {len(excel_df)}")
    print(f"Target 5% years: {len(target_df)}")
    print(f"Years with ~5% first half and very strong second half: {len(strong_df)}")

def get_negative_reason(year):
    """Get specific historical events that caused negative second half performance"""
    reasons = {
        1929: "Black Tuesday crash (Oct 29) - speculative bubble burst, margin calls triggered mass selling",
        1930: "Bank failures accelerated - 1,350 banks failed, deflation spiral began",
        1934: "Gold Reserve Act (Jan 30) - dollar devaluation, banking system restructuring",
        1937: "Roosevelt Recession - Fed doubled bank reserves, Social Security payroll tax debut",
        1941: "Pearl Harbor attack (Dec 7) - Dow fell 3.5% next day, war uncertainty",
        1946: "Post-war inflation surge - price controls ended, labor strikes (coal, steel, railroads)",
        1950: "Korean War outbreak (June 25) - invasion fears, military spending surge",
        1956: "Suez Canal crisis - oil supplies disrupted, British-French-Israeli invasion",
        1957: "Soviet Sputnik launch (Oct 4) - space race shock, recession began",
        1962: "Cuban Missile Crisis (Oct 16-28) - nuclear war fears, steel price battle",
        1966: "Vietnam War inflation - Fed tightened policy, Regulation Q credit crunch",
        1971: "Nixon closes gold window (Aug 15) - Bretton Woods system collapsed",
        1973: "Arab oil embargo (Oct 20) - oil prices quadrupled, Watergate scandal",
        1974: "Nixon resignation (Aug 9) - Watergate crisis, oil crisis deepened",
        1976: "Presidential election uncertainty - Carter energy policies, stagflation fears",
        1978: "Iran Shah's government destabilizing - oil supply concerns, dollar weakness",
        1979: "Iranian Revolution - oil prices doubled, inflation hit 9%",
        1980: "Iran-Iraq War - oil production dropped 7%, inflation fears",
        1982: "Volcker Shock - Fed rates at 20%, Latin American debt crisis",
        1987: "Black Monday (Oct 19) - program trading triggered 22% single-day drop",
        1990: "Iraq invades Kuwait (Aug 2) - oil prices doubled, recession began",
        1998: "Russian financial crisis (Aug 17) - ruble devaluation, LTCM collapse",
        2000: "Dot-com earnings warnings - Pets.com, Webvan failures exposed bubble",
        2001: "September 11 attacks - markets closed week, Dow lost 685 points",
        2007: "Bear Stearns hedge funds collapse (June) - subprime crisis revealed",
        2008: "Lehman Brothers bankruptcy (Sep 15) - credit markets froze globally",
        2011: "U.S. debt downgrade (Aug 5) - S&P cut AAA rating, European debt crisis",
        2015: "China market crash (Aug 24) - yuan devaluation, commodity price collapse",
        2018: "U.S.-China trade war - tariffs on $380 billion imports, volatility surge",
        2020: "COVID-19 pandemic (Mar) - WHO declares pandemic, oil price war",
        2022: "Ukraine invasion (Feb 24) - Russia attacks, inflation hit 7.5%"
    }
    return reasons.get(year, f"Economic disruption or policy shock (year {year})")

def get_lower_reason(year):
    """Get specific historical events that caused second half underperformance"""
    reasons = {
        1929: "Speculative bubble peaked - margin buying reached 90%, leverage unwound",
        1930: "Hawley-Smoot Tariff (June 17) - international trade collapsed, bank runs",
        1934: "Securities Exchange Act (June 6) - new regulations, trading restrictions",
        1944: "D-Day invasion (June 6) - war outcome uncertain, post-war planning began",
        1946: "Employment Act signed - government role in economy expanded, uncertainty",
        1951: "Korean War escalation - Chinese intervention, nuclear war fears",
        1952: "Steel strike (June) - Truman seizes mills, Supreme Court overturns",
        1956: "Federal Reserve tightening - discount rate raised 3 times, credit squeeze",
        1957: "Little Rock crisis (Sep) - federal troops deployed, racial tensions",
        1959: "Steel strike (July-Nov) - 116-day strike, longest in steel history",
        1964: "Gulf of Tonkin incident (Aug 2) - Vietnam War escalation authorized",
        1965: "Watts riots (Aug 11-16) - civil unrest, Great Society costs questioned",
        1967: "Six-Day War (June 5-10) - oil embargo threatened, Middle East tensions",
        1968: "Tet Offensive (Jan 30) - Vietnam War turning point, social upheaval",
        1971: "Pentagon Papers published (June 13) - Vietnam War credibility gap",
        1976: "Swine flu vaccination program - public health scare, economic concerns",
        1978: "Camp David Accords (Sep 17) - Middle East peace process, oil volatility",
        1979: "Iran hostage crisis (Nov 4) - oil shock, Fed policy tightening begins",
        1987: "Portfolio insurance strategies - computer program trading amplified crash",
        1988: "Savings & Loan crisis emerging - real estate bubble bursting",
        1990: "Saddam Hussein oil price manipulation - strategic petroleum reserve concerns",
        1993: "Clinton healthcare reform - managed care uncertainty, pharma concerns",
        1999: "Fed rate hikes (June-Nov) - Y2K liquidity concerns, tech valuations",
        2000: "Microsoft antitrust ruling (June) - tech monopoly breakup fears",
        2005: "Fed rate hikes accelerated - housing bubble concerns, Katrina impact",
        2007: "Bear Stearns bailout (June) - first major subprime casualty",
        2008: "Fannie Mae/Freddie Mac conservatorship (Sep 7) - mortgage system collapse",
        2012: "European Central Bank crisis - Greek default fears, fiscal cliff",
        2014: "Russian sanctions imposed - oil price warfare, emerging market stress",
        2015: "Fed rate hike cycle begins - first increase since 2006, dollar surge",
        2016: "Brexit referendum (June 23) - EU integration questioned, trade uncertainty",
        2025: "Federal Reserve policy uncertainty - inflation persistence, labor market"
    }
    return reasons.get(year, f"Market consolidation or momentum shift (year {year})")

def get_strong_reason(year):
    """Get historical reasons for very strong second half performance (>12%)"""
    reasons = {
        1935: "New Deal programs taking effect - WPA launched, banking confidence restored",
        1954: "Post-Korean War economic boom - Eisenhower infrastructure spending, suburban growth",
        1958: "Recession recovery - Federal Reserve cuts rates, NASA created, space race begins",
        1970: "Penn Central bankruptcy resolved - government intervention, liquidity restored",
        1974: "Nixon resignation relief (Aug 9) - Watergate uncertainty ended, Ford stability",
        1975: "Recession bottoming out - Fed cuts rates, oil crisis subsiding, consumer confidence",
        1982: "Fed pivot from Volcker tightening - recession ending, inflation breaking, bull market start",
        1991: "Gulf War quick victory - oil prices collapsed, recession ending, tech boom beginning",
        1995: "Internet revolution accelerating - Netscape IPO, Windows 95, productivity gains",
        2009: "Financial crisis recovery - Fed QE, stimulus spending, banking system stabilized",
        2016: "Trump election surprise - deregulation expectations, tax reform hopes, infrastructure spending",
        2020: "COVID vaccine breakthrough - Pfizer/Moderna approvals, reopening optimism, Fed support"
    }
    return reasons.get(year, f"Strong economic momentum and investor optimism (year {year})")

def get_normal_reason(year):
    """Get historical context for normal market performance"""
    reasons = {
        1928: "Pre-crash euphoria - speculation building, credit expansion, optimism peak",
        1932: "Depression bottom forming - FDR election, bank holiday preparation, hope emerging",
        1933: "New Deal honeymoon - banking system reopened, alphabet agencies launched",
        1936: "Election year confidence - Roosevelt reelection, economy recovering steadily",
        1937: "Recession interruption - premature fiscal tightening, labor unrest, uncertainty",
        1940: "War economy mobilization - Lend-Lease program, defense spending, employment rising",
        1942: "Wartime production peak - rationing implemented, full employment, victory bonds",
        1945: "War ending transition - V-J Day, reconversion planning, consumer demand pent-up",
        1949: "Post-war normalization - NATO formed, Marshall Plan, consumer economy emerging",
        1953: "Korean War ending - armistice signed, defense spending declining, normalization",
        1961: "Kennedy optimism - New Frontier, space program, economic growth resuming",
        1963: "Post-assassination recovery - Johnson continuity, civil rights progress, growth steady",
        1972: "Election year stability - Nixon China opening, détente, wage controls temporary success",
        1977: "Carter early presidency - energy policy focus, environmental regulations, steady growth",
        1983: "Reagan recovery continuing - tax cuts effective, military buildup, inflation conquered",
        1985: "Economic expansion sustained - Plaza Accord, dollar adjustment, trade improving",
        1992: "Election transition - Clinton victory, technology advancing, globalization accelerating",
        1994: "Fed tightening cycle - inflation fears, bond market vigilantes, economic soft landing",
        1997: "Asian financial crisis contained - strong dollar, productivity gains, bubble forming",
        2003: "Iraq War concluded - major combat operations ended, tax cuts, housing boom",
        2006: "Housing bubble peak - subprime expansion, consumer confidence, credit abundant",
        2010: "Recovery taking hold - stimulus working, corporate profits recovering, employment stabilizing",
        2013: "QE tapering discussion - Fed policy normalization, housing recovery, jobs improving",
        2017: "Trump policies implemented - tax cuts passed, deregulation, infrastructure hopes",
        2019: "Trade war truce hopes - China negotiations, Fed pause, corporate earnings stable",
        2021: "Reopening economy - vaccine distribution, stimulus spending, supply chain challenges",
        2022: "Fed tightening cycle - inflation combat, rate hikes, economic cooling",
        2023: "Resilient economy - soft landing hopes, AI revolution, banking stress contained"
    }
    return reasons.get(year, f"Steady economic growth and market stability (year {year})")


if __name__ == "__main__":
    # Run comprehensive analysis with both console output and Excel creation
    print("S&P 500 Comprehensive Analysis")
    print("=" * 50)
    
    # You can control what gets generated:
    # analyze_sp500_returns(create_excel=True, show_console=True)   # Both (default)
    # analyze_sp500_returns(create_excel=True, show_console=False)  # Excel only
    # analyze_sp500_returns(create_excel=False, show_console=True)  # Console only
    
    df = analyze_sp500_returns(create_excel=True, show_console=True)