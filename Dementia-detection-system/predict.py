import pandas as pd
import numpy as np
import warnings
import os
from datetime import datetime
from matplotlib.backends.backend_pdf import PdfPages
warnings.filterwarnings('ignore')

# Load the data (replace with your file path)
df = pd.read_csv('score.csv')

# For this example, I'll create the DataFrame from your data
# (Assuming you have the data loaded as 'df')

def calculate_dementia_risk(df):
    """
    Calculate dementia risk score for each user based on multiple factors:
    - Lower accuracy = higher risk
    - Higher error counts = higher risk
    - Slower reaction times = higher risk
    - Decline across attempts = higher risk
    
    Returns risk score (0-100, where higher = higher risk)
    """
    
    risk_factors = []
    
    for user in df['user_id'].unique():
        user_data = df[df['user_id'] == user]
        
        # Factor 1: Average accuracy (lower accuracy = higher risk)
        avg_accuracy = user_data['accuracy'].mean()
        accuracy_risk = max(0, 100 - avg_accuracy)  # If avg_accuracy is 80%, risk = 20
        
        # Factor 2: Error count (more errors = higher risk)
        avg_errors = user_data['error_count'].mean()
        # Normalize errors to 0-30 scale (assuming max ~15 errors)
        error_risk = min(30, (avg_errors / 15) * 30)
        
        # Factor 3: Reaction time (slower = higher risk)
        avg_reaction = user_data['reaction_time_ms'].mean()
        # Normalize: assume 200-5000ms range
        reaction_risk = min(30, ((avg_reaction - 200) / 4800) * 30)
        
        # Factor 4: Consistency/decline (check performance trend)
        attempt_1 = user_data[user_data['attempt_no'] == 1]['accuracy'].mean()
        attempt_3 = user_data[user_data['attempt_no'] == 3]['accuracy'].mean()
        
        if pd.notna(attempt_1) and pd.notna(attempt_3):
            decline = attempt_1 - attempt_3
            # If declining (positive decline = getting worse)
            decline_risk = min(20, max(0, decline))  # Cap at 20
        else:
            decline_risk = 10  # Default medium risk if insufficient data
        
        # Factor 5: Cognitive domain weaknesses
        # Check if consistently poor in certain domains
        domain_avg = user_data.groupby('cognitive_domain')['accuracy'].mean()
        poor_domains = sum(domain_avg < 70)  # Domains below 70% accuracy
        domain_risk = poor_domains * 5  # 5 points per weak domain
        
        # Total risk score (0-100)
        total_risk = accuracy_risk + error_risk + reaction_risk + decline_risk + domain_risk
        total_risk = min(100, total_risk)  # Cap at 100
        
        risk_factors.append({
            'user_id': user,
            'dementia_risk_score': round(total_risk, 2),
            'risk_category': categorize_risk(total_risk),
            'avg_accuracy': round(avg_accuracy, 2),
            'avg_errors': round(avg_errors, 2),
            'avg_reaction_time': round(avg_reaction, 2),
            'weak_domains': poor_domains
        })
    
    return pd.DataFrame(risk_factors)

def categorize_risk(score):
    """Categorize risk score into levels"""
    if score < 30:
        return 'Low Risk'
    elif score < 50:
        return 'Moderate Risk'
    elif score < 70:
        return 'High Risk'
    else:
        return 'Very High Risk'

def calculate_accuracy_metrics(df):
    """
    Calculate comprehensive accuracy metrics for each user
    """
    accuracy_metrics = []
    
    for user in df['user_id'].unique():
        user_data = df[df['user_id'] == user]
        
        # Overall accuracy
        overall_accuracy = user_data['accuracy'].mean()
        
        # Accuracy by attempt
        accuracy_by_attempt = user_data.groupby('attempt_no')['accuracy'].mean().to_dict()
        
        # Accuracy by cognitive domain
        accuracy_by_domain = user_data.groupby('cognitive_domain')['accuracy'].mean().to_dict()
        
        # Best and worst performing games
        game_accuracy = user_data.groupby('game_id')['accuracy'].mean()
        best_game = game_accuracy.idxmax() if not game_accuracy.empty else None
        best_accuracy = game_accuracy.max() if not game_accuracy.empty else None
        worst_game = game_accuracy.idxmin() if not game_accuracy.empty else None
        worst_accuracy = game_accuracy.min() if not game_accuracy.empty else None
        
        # Accuracy stability (standard deviation)
        accuracy_std = user_data['accuracy'].std()
        
        # Accuracy trend (improving or declining)
        if len(user_data['attempt_no'].unique()) >= 2:
            attempt1_acc = accuracy_by_attempt.get(1, np.nan)
            attempt3_acc = accuracy_by_attempt.get(3, np.nan)
            if pd.notna(attempt1_acc) and pd.notna(attempt3_acc):
                trend = attempt3_acc - attempt1_acc
                trend_direction = 'Improving' if trend > 0 else 'Declining' if trend < 0 else 'Stable'
            else:
                trend = np.nan
                trend_direction = 'Insufficient Data'
        else:
            trend = np.nan
            trend_direction = 'Insufficient Data'
        
        accuracy_metrics.append({
            'user_id': user,
            'overall_accuracy': round(overall_accuracy, 2),
            'accuracy_std': round(accuracy_std, 2),
            'best_game': best_game,
            'best_accuracy': round(best_accuracy, 2) if best_accuracy else None,
            'worst_game': worst_game,
            'worst_accuracy': round(worst_accuracy, 2) if worst_accuracy else None,
            'accuracy_trend': round(trend, 2) if pd.notna(trend) else None,
            'trend_direction': trend_direction,
            'attempt_1_accuracy': round(accuracy_by_attempt.get(1, 0), 2),
            'attempt_2_accuracy': round(accuracy_by_attempt.get(2, 0), 2),
            'attempt_3_accuracy': round(accuracy_by_attempt.get(3, 0), 2),
            **{f'domain_{k}_accuracy': round(v, 2) for k, v in accuracy_by_domain.items()}
        })
    
    return pd.DataFrame(accuracy_metrics)

def calculate_game_performance(df):
    """
    Calculate average performance per game for each user
    Returns detailed performance metrics for each game
    """
    
    # Pivot table for game performance
    game_performance = df.pivot_table(
        index='user_id',
        columns='game_id',
        values=['accuracy', 'score', 'reaction_time_ms', 'error_count', 'completion_time_sec'],
        aggfunc='mean'
    ).round(2)
    
    # Flatten column names
    game_performance.columns = [f'{col[1]}_{col[0]}' for col in game_performance.columns]
    game_performance = game_performance.reset_index()
    
    # Calculate additional per-game metrics
    game_stats = []
    
    for user in df['user_id'].unique():
        user_data = df[df['user_id'] == user]
        
        # Number of games played
        games_played = user_data['game_id'].nunique()
        total_sessions = len(user_data)
        
        # Best performing game (by score)
        game_avg_score = user_data.groupby('game_id')['score'].mean()
        best_game_score = game_avg_score.idxmax() if not game_avg_score.empty else None
        best_score = game_avg_score.max() if not game_avg_score.empty else None
        
        # Most improved game (comparing attempt 1 and 3)
        improved_games = []
        for game in user_data['game_id'].unique():
            game_data = user_data[user_data['game_id'] == game]
            attempt1 = game_data[game_data['attempt_no'] == 1]['score'].mean()
            attempt3 = game_data[game_data['attempt_no'] == 3]['score'].mean()
            
            if pd.notna(attempt1) and pd.notna(attempt3):
                improvement = attempt3 - attempt1
                if improvement > 0:
                    improved_games.append((game, improvement))
        
        if improved_games:
            most_improved = max(improved_games, key=lambda x: x[1])
            most_improved_game = most_improved[0]
            most_improved_value = most_improved[1]
        else:
            most_improved_game = None
            most_improved_value = None
        
        game_stats.append({
            'user_id': user,
            'games_played': games_played,
            'total_sessions': total_sessions,
            'best_game_by_score': best_game_score,
            'best_score': round(best_score, 2) if best_score else None,
            'most_improved_game': most_improved_game,
            'most_improved_value': round(most_improved_value, 2) if most_improved_value else None
        })
    
    game_stats_df = pd.DataFrame(game_stats)
    
    # Merge with pivot table
    final_game_performance = pd.merge(game_stats_df, game_performance, on='user_id', how='left')
    
    return final_game_performance

def generate_comprehensive_report(df):
    """
    Generate a comprehensive report combining all metrics
    """
    
    print("=" * 80)
    print("COGNITIVE PERFORMANCE ANALYSIS REPORT")
    print("=" * 80)
    
    # Calculate all metrics
    print("\n CALCULATING METRICS...\n")
    
    risk_df = calculate_dementia_risk(df)
    accuracy_df = calculate_accuracy_metrics(df)
    game_df = calculate_game_performance(df)
    
    # Merge all dataframes
    comprehensive_df = risk_df.merge(accuracy_df, on='user_id', how='outer')
    comprehensive_df = comprehensive_df.merge(game_df, on='user_id', how='outer')
    
    # Reorder columns for better readability
    base_columns = ['user_id', 'dementia_risk_score', 'risk_category', 'overall_accuracy', 
                    'accuracy_trend', 'trend_direction', 'games_played', 'total_sessions']
    
    other_columns = [col for col in comprehensive_df.columns if col not in base_columns]
    comprehensive_df = comprehensive_df[base_columns + other_columns]
    
    # Display summary
    print(" SUMMARY STATISTICS:")
    print("-" * 50)
    print(f"Total Users Analyzed: {len(comprehensive_df)}")
    print(f"Average Dementia Risk Score: {comprehensive_df['dementia_risk_score'].mean():.2f}")
    print(f"Average Overall Accuracy: {comprehensive_df['overall_accuracy'].mean():.2f}%")
    print(f"Users with Improving Trend: {(comprehensive_df['trend_direction'] == 'Improving').sum()}")
    print(f"Users with Declining Trend: {(comprehensive_df['trend_direction'] == 'Declining').sum()}")
    
    print("\n RISK CATEGORY DISTRIBUTION:")
    print(comprehensive_df['risk_category'].value_counts().to_string())
    
    print("\n" + "=" * 80)
    
    return comprehensive_df

def visualize_results(comprehensive_df, df, pdf=None):
    """
    Create visualizations for the analysis
    """
    try:
        import matplotlib.pyplot as plt
        import seaborn as sns
        
        # Set style
        plt.style.use('seaborn-v0_8-darkgrid')
        sns.set_palette("husl")
        
        # Create figure with subplots
        fig = plt.figure(figsize=(20, 12))
        
        # 1. Dementia Risk Scores by User
        ax1 = plt.subplot(2, 3, 1)
        bars = ax1.bar(range(len(comprehensive_df)), comprehensive_df['dementia_risk_score'])
        ax1.set_xlabel('User ID')
        ax1.set_ylabel('Risk Score')
        ax1.set_title('Dementia Risk Score by User')
        ax1.set_xticks(range(len(comprehensive_df)))
        ax1.set_xticklabels(comprehensive_df['user_id'])
        
        # Color bars by risk category
        colors = {'Low Risk': 'green', 'Moderate Risk': 'yellow', 
                 'High Risk': 'orange', 'Very High Risk': 'red'}
        for bar, category in zip(bars, comprehensive_df['risk_category']):
            bar.set_color(colors.get(category, 'blue'))
        
        # 2. Overall Accuracy by User
        ax2 = plt.subplot(2, 3, 2)
        ax2.bar(range(len(comprehensive_df)), comprehensive_df['overall_accuracy'], color='skyblue')
        ax2.set_xlabel('User ID')
        ax2.set_ylabel('Accuracy (%)')
        ax2.set_title('Overall Accuracy by User')
        ax2.set_xticks(range(len(comprehensive_df)))
        ax2.set_xticklabels(comprehensive_df['user_id'])
        
        # 3. Game Performance Heatmap
        ax3 = plt.subplot(2, 3, 3)
        game_cols = [col for col in comprehensive_df.columns if 'accuracy' in col and 'domain' not in col 
                    and col not in ['overall_accuracy', 'attempt_1_accuracy', 'attempt_2_accuracy', 'attempt_3_accuracy']]
        game_cols = [col for col in game_cols if '_accuracy' in col and col.count('_') == 1]
        
        if game_cols:
            game_data = comprehensive_df[['user_id'] + game_cols].set_index('user_id')
            sns.heatmap(game_data, annot=True, fmt='.1f', cmap='YlOrRd', ax=ax3)
            ax3.set_title('Game Performance Heatmap')
        
        # 4. Attempt-wise Accuracy Trend
        ax4 = plt.subplot(2, 3, 4)
        attempt_data = comprehensive_df[['user_id', 'attempt_1_accuracy', 'attempt_2_accuracy', 'attempt_3_accuracy']]
        attempt_data = attempt_data.dropna()
        
        for _, row in attempt_data.iterrows():
            ax4.plot([1, 2, 3], [row['attempt_1_accuracy'], row['attempt_2_accuracy'], row['attempt_3_accuracy']], 
                    marker='o', label=f"User {int(row['user_id'])}")
        
        ax4.set_xlabel('Attempt Number')
        ax4.set_ylabel('Accuracy (%)')
        ax4.set_title('Learning Curves by User')
        ax4.set_xticks([1, 2, 3])
        ax4.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
        
        # 5. Risk Score Distribution
        ax5 = plt.subplot(2, 3, 5)
        risk_counts = comprehensive_df['risk_category'].value_counts()
        colors_map = [colors.get(cat, 'blue') for cat in risk_counts.index]
        ax5.pie(risk_counts.values, labels=risk_counts.index, autopct='%1.1f%%', colors=colors_map)
        ax5.set_title('Risk Category Distribution')
        
        # 6. Correlation between metrics
        ax6 = plt.subplot(2, 3, 6)
        metrics = comprehensive_df[['dementia_risk_score', 'overall_accuracy', 'avg_errors', 'avg_reaction_time']].dropna()
        if len(metrics) > 1:
            corr_matrix = metrics.corr()
            sns.heatmap(corr_matrix, annot=True, fmt='.2f', cmap='coolwarm', ax=ax6)
            ax6.set_title('Metric Correlations')
        
        plt.tight_layout()
        
        # Save to PDF if pdf object is provided
        if pdf:
            pdf.savefig(fig)
        
        plt.show()
        
    except ImportError:
        print("Matplotlib or Seaborn not installed. Skipping visualizations.")
        print("Install with: pip install matplotlib seaborn")

def export_to_pdf(comprehensive_df, df, report_text):
    """
    Export the entire report and visualizations to a PDF file
    """
    try:
        import matplotlib.pyplot as plt
        from matplotlib.backends.backend_pdf import PdfPages
        
        # Generate unique filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        pdf_filename = f"cognitive_analysis_report_{timestamp}.pdf"
        
        # Create PDF
        with PdfPages(pdf_filename) as pdf:
            # First page: Report summary
            fig = plt.figure(figsize=(11, 8.5))
            ax = fig.add_subplot(111)
            ax.axis('off')
            
            # Add report title
            ax.text(0.5, 0.95, "COGNITIVE PERFORMANCE ANALYSIS REPORT", 
                   fontsize=16, ha='center', fontweight='bold')
            ax.text(0.5, 0.9, f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", 
                   fontsize=10, ha='center')
            
            # Add summary statistics
            y_pos = 0.8
            summary_lines = report_text.split('\n')
            for line in summary_lines:
                if line.strip():
                    ax.text(0.1, y_pos, line, fontsize=9, va='top')
                    y_pos -= 0.03
            
            # Add user results table
            y_pos -= 0.1
            ax.text(0.1, y_pos, "DETAILED RESULTS BY USER:", fontsize=12, fontweight='bold', va='top')
            y_pos -= 0.05
            
            # Create table data
            display_cols = ['user_id', 'dementia_risk_score', 'risk_category', 'overall_accuracy', 
                           'trend_direction', 'games_played']
            table_data = comprehensive_df[display_cols].round(2).values
            
            # Add table
            table = ax.table(cellText=table_data, colLabels=display_cols, 
                           loc='center', bbox=[0.1, y_pos-0.4, 0.8, 0.4])
            table.auto_set_font_size(False)
            table.set_fontsize(8)
            
            pdf.savefig(fig)
            plt.close()
            
            # Add visualization pages
            import matplotlib.pyplot as plt
            import seaborn as sns
            
            # Set style
            plt.style.use('seaborn-v0_8-darkgrid')
            sns.set_palette("husl")
            
            # Create visualizations and save to PDF
            visualize_results(comprehensive_df, df, pdf)
            
            # Add individual user reports
            for user in comprehensive_df['user_id'].unique():
                user_data = comprehensive_df[comprehensive_df['user_id'] == user].iloc[0]
                
                fig = plt.figure(figsize=(11, 8.5))
                ax = fig.add_subplot(111)
                ax.axis('off')
                
                # User report header
                ax.text(0.5, 0.95, f"USER {int(user)} REPORT", 
                       fontsize=16, ha='center', fontweight='bold')
                
                # User metrics
                metrics = [
                    f"DEMENTIA RISK: {user_data['dementia_risk_score']} - {user_data['risk_category']}",
                    f"OVERALL ACCURACY: {user_data['overall_accuracy']}%",
                    f"PERFORMANCE TREND: {user_data['trend_direction']}",
                    f"GAMES PLAYED: {user_data['games_played']}",
                    f"BEST GAME: {user_data['best_game_by_score']} (Score: {user_data['best_score']})",
                    f"MOST IMPROVED GAME: {user_data['most_improved_game']}"
                ]
                
                y_pos = 0.85
                for metric in metrics:
                    ax.text(0.1, y_pos, metric, fontsize=11, va='top')
                    y_pos -= 0.05
                
                # Domain performance
                domain_cols = [col for col in comprehensive_df.columns if 'domain_' in col and 'accuracy' in col]
                if domain_cols:
                    ax.text(0.1, y_pos, "DOMAIN PERFORMANCE:", fontsize=12, fontweight='bold', va='top')
                    y_pos -= 0.05
                    
                    for col in domain_cols:
                        domain = col.replace('domain_', '').replace('_accuracy', '')
                        ax.text(0.1, y_pos, f"  • {domain}: {user_data[col]}%", fontsize=10, va='top')
                        y_pos -= 0.04
                
                pdf.savefig(fig)
                plt.close()
            
            print(f"\n PDF report exported successfully: {pdf_filename}")
            
    except Exception as e:
        print(f"Error exporting to PDF: {e}")
        print("Make sure matplotlib is installed: pip install matplotlib")

# Main execution
if __name__ == "__main__":
    # Assuming your data is loaded in df
    # df = pd.read_csv('your_dementia_data.csv')
    
    # For demonstration, let's create a sample if df doesn't exist
    # (Replace this with your actual data loading)
    
    try:
        # Check if df exists, if not create from your data
        if 'df' not in locals():
            # Your data as provided
            data = """user_id,game_id,cognitive_domain,attempt_no,accuracy,reaction_time_ms,completion_time_sec,error_count,score,session_date
8,Memory_Grid,Working Memory,1,66.67,1967.13,10.19,1,200,2026-01-18 20:48:45
3,Letter_Alert,Attention,1,65.5,485.67,28.45,8,456.78,2026-01-19 17:58:27
... (your full data)"""
            
            # Save to temporary file and read
            import io
            df = pd.read_csv(io.StringIO(data))
        
        # Generate comprehensive report
        print("Generating comprehensive analysis...")
        results = generate_comprehensive_report(df)
        
        # Capture report text for PDF
        report_text = f"""SUMMARY STATISTICS:
Total Users Analyzed: {len(results)}
Average Dementia Risk Score: {results['dementia_risk_score'].mean():.2f}
Average Overall Accuracy: {results['overall_accuracy'].mean():.2f}%
Users with Improving Trend: {(results['trend_direction'] == 'Improving').sum()}
Users with Declining Trend: {(results['trend_direction'] == 'Declining').sum()}

RISK CATEGORY DISTRIBUTION:
{results['risk_category'].value_counts().to_string()}"""
        
        # Display results for each user
        print("\n DETAILED RESULTS BY USER:")
        print("=" * 80)
        
        # Select key columns for display
        display_cols = ['user_id', 'dementia_risk_score', 'risk_category', 'overall_accuracy', 
                       'trend_direction', 'games_played', 'best_game_by_score', 'most_improved_game']
        
        display_df = results[display_cols].copy()
        print(display_df.to_string(index=False))
        
        # Save to CSV
        results.to_csv('dementia_analysis_results.csv', index=False)
        print("\n Full results saved to 'dementia_analysis_results.csv'")
        
        # Create visualizations
        visualize_results(results, df)
        
        # Export to PDF
        export_to_pdf(results, df, report_text)
        
        # Export individual user reports
        print("\n Generating individual user reports...")
        
        for user in results['user_id'].unique():
            user_data = results[results['user_id'] == user].iloc[0]
            
            print(f"\n{'='*50}")
            print(f"USER {int(user)} REPORT")
            print(f"{'='*50}")
            print(f" DEMENTIA RISK: {user_data['dementia_risk_score']} - {user_data['risk_category']}")
            print(f" OVERALL ACCURACY: {user_data['overall_accuracy']}%")
            print(f" PERFORMANCE TREND: {user_data['trend_direction']}")
            print(f" GAMES PLAYED: {user_data['games_played']}")
            print(f" BEST GAME: {user_data['best_game_by_score']} (Score: {user_data['best_score']})")
            print(f" MOST IMPROVED GAME: {user_data['most_improved_game']}")
            
            # Domain-specific performance
            domain_cols = [col for col in results.columns if 'domain_' in col and 'accuracy' in col]
            if domain_cols:
                print("\n DOMAIN PERFORMANCE:")
                for col in domain_cols:
                    domain = col.replace('domain_', '').replace('_accuracy', '')
                    print(f"  • {domain}: {user_data[col]}%")
        
    except Exception as e:
        print(f"Error: {e}")
        print("Please ensure your data is properly loaded into a DataFrame called 'df'")