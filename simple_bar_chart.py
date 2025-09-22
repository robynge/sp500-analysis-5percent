import matplotlib.pyplot as plt
import numpy as np
from sp500_comprehensive_analysis import analyze_sp500_returns

def create_simple_bar_chart():
    """
    Create a simple bar chart showing first half and second half returns for all years
    """
    
    # Get the analysis data
    print("Running S&P 500 analysis...")
    df = analyze_sp500_returns(create_excel=False, show_console=False)
    
    # Prepare data
    years = df['Year'].values
    first_half = df['Period_Return'].values
    second_half = df['Second_Half_Return'].values
    
    # Determine colors and alphas based on conditions
    colors_first = []
    colors_second = []
    alphas_first = []
    alphas_second = []
    
    for _, row in df.iterrows():
        is_target = row['Target_Period']  # First half ~5% (4.5-5.5%)
        is_negative_second = row['Second_Half_Return'] < 0
        is_lower_second = row['Second_Half_Return'] < row['Period_Return']
        is_very_strong_second = row['Second_Half_Return'] > 12.0  # Very strong second half
        
        # First half colors - more vivid/saturated
        if is_target:
            colors_first.append('dodgerblue')  # Vivid blue for target first half
            alphas_first.append(1.0)
        else:
            colors_first.append('lightgray')  # Gray for non-target
            alphas_first.append(0.7)  # 70% opacity for other years
        
        # Second half colors
        if is_target and is_negative_second:
            colors_second.append('red')  # Red for target first half + negative second half
            alphas_second.append(1.0)
        elif is_target and is_lower_second:
            colors_second.append('orange')  # Orange for target first half + lower second half
            alphas_second.append(1.0)
        elif is_target and is_very_strong_second:  # NEW: Very strong second half
            colors_second.append('darkgreen')  # Dark green for very strong second half
            alphas_second.append(1.0)
        elif is_target:  # Target first half but better second half (but not very strong)
            colors_second.append('lightgreen')  # Light green for target first half + better second half
            alphas_second.append(0.7)  # 70% opacity
        else:
            colors_second.append('lightgray')  # Gray for all other cases
            alphas_second.append(0.7)  # 70% opacity for other years
    
    # Create the plot with much larger size
    fig, ax = plt.subplots(figsize=(30, 10))
    
    # Set width of bars - make them thinner for better separation
    width = 0.25
    x_pos = np.arange(len(years))
    
    # Add semi-transparent dashed lines between bars for each year
    for i, x in enumerate(x_pos):
        ax.axvline(x=x, color='gray', linestyle='--', alpha=0.3, linewidth=0.8, zorder=0)
    
    # Create bars without borders and with custom alphas (need to create individually for different alphas)
    bars1 = []
    bars2 = []
    
    for i, (x, fh, sh, c1, c2, a1, a2) in enumerate(zip(x_pos, first_half, second_half, colors_first, colors_second, alphas_first, alphas_second)):
        bar1 = ax.bar(x - width/2, fh, width, color=c1, edgecolor='none', alpha=a1)
        bar2 = ax.bar(x + width/2, sh, width, color=c2, edgecolor='none', alpha=a2)
        bars1.extend(bar1)
        bars2.extend(bar2)
    
    # Add horizontal line at zero
    ax.axhline(y=0, color='black', linestyle='-', alpha=0.3)
    
    # Customize the plot
    ax.set_xlabel('Year', fontweight='bold', fontsize=12)
    ax.set_ylabel('Return (%)', fontweight='bold', fontsize=12)
    ax.set_title('S&P 500: First Half vs Second Half Returns (1928-2025)\nHighlighted: Around 5% First Half with Lower/Negative Second Half', 
                 fontweight='bold', fontsize=14, pad=20)
    
    # Set x-axis - show every 2nd year for better readability
    ax.set_xticks(x_pos[::2])  # Show every 2nd year
    ax.set_xticklabels(years[::2], rotation=45, fontsize=10)
    
    # Add minor ticks for all years
    ax.set_xticks(x_pos, minor=True)
    
    # Add grid
    ax.grid(True, alpha=0.3, axis='y')
    
    # Remove plot area border/spines
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_linewidth(0.5)
    ax.spines['bottom'].set_linewidth(0.5)
    
    # Create custom legend
    from matplotlib.patches import Patch
    legend_elements = [
        Patch(facecolor='dodgerblue', edgecolor='none', label='First Half (around 5%)'),
        Patch(facecolor='darkgreen', edgecolor='none', label='Second Half: Very Strong (>12%) after around 5% first half'),
        Patch(facecolor='lightgreen', edgecolor='none', alpha=0.7, label='Second Half: Better than around 5% first half'),
        Patch(facecolor='orange', edgecolor='none', label='Second Half: Lower than around 5% first half'),
        Patch(facecolor='red', edgecolor='none', label='Second Half: Negative after around 5% first half'),
        Patch(facecolor='lightgray', edgecolor='none', alpha=0.7, label='All other years')
    ]
    ax.legend(handles=legend_elements, loc='upper right', fontsize=10)
    
    # Summary calculations for console output
    target_years = df[df['Target_Period'] == True]
    negative_count = len(target_years[target_years['Second_Half_Return'] < 0])
    lower_count = len(target_years[target_years['Second_Half_Return'] < target_years['Period_Return']])
    very_strong_count = len(target_years[target_years['Second_Half_Return'] > 12.0])
    better_count = len(target_years[target_years['Second_Half_Return'] > target_years['Period_Return']])
    
    print(f"Summary:")
    print(f"• Total years with around 5% first half: {len(target_years)}")
    print(f"• Years with very strong second half (>12%): {very_strong_count} (Dark green bars)")
    print(f"• Years with better second half: {better_count} (Light + Dark green bars)")
    print(f"• Years with lower second half: {lower_count} (Orange + Red bars)")
    print(f"• Years with negative second half: {negative_count} (Red bars)")
    print(f"• Success rate achieving better second half: {better_count/len(target_years)*100:.1f}%")
    print(f"• Rate of very strong second half: {very_strong_count/len(target_years)*100:.1f}%")
    
    plt.tight_layout()
    
    # Save the plot
    filename = '/Users/mfr/Library/CloudStorage/Dropbox/Robyn/Python_Projects/ClaudeCode/SP500_Analysis/Simple_SP500_Bar_Chart.png'
    plt.savefig(filename, dpi=300, bbox_inches='tight')
    print(f"\nSimple bar chart saved: {filename}")
    
    # Show the plot
    plt.show()
    
    return fig

if __name__ == "__main__":
    create_simple_bar_chart()