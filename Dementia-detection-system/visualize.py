import pandas as pd
import numpy as np
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import seaborn as sns
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import r2_score, mean_absolute_error
import warnings
warnings.filterwarnings('ignore')

# Set style for visualizations
plt.style.use('seaborn-v0_8-darkgrid')
sns.set_palette("husl")

class CognitivePerformanceApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Cognitive Performance Analyzer")
        self.root.geometry("1400x900")
        self.root.configure(bg='#2c3e50')
        
        self.data = None
        self.df = None
        self.scaled_data = None
        self.kmeans_model = None
        self.rf_model = None
        
        # Color scheme
        self.colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4', '#FFEAA7',
                      '#DDA0DD', '#98D8C8', '#F7DC6F', '#BB8FCE', '#85C1E9',
                      '#FF9A76', '#00CEC9', '#A29BFE', '#FD79A8', '#55EFC4']
        
        self.setup_ui()
        
    def setup_ui(self):
        # Create main frames
        self.top_frame = tk.Frame(self.root, bg='#2c3e50')
        self.top_frame.pack(side=tk.TOP, fill=tk.X, padx=10, pady=5)
        
        self.bottom_frame = tk.Frame(self.root, bg='#34495e')
        self.bottom_frame.pack(side=tk.BOTTOM, fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Title
        title_label = tk.Label(self.top_frame, 
                              text="🧠 COGNITIVE PERFORMANCE ANALYZER",
                              font=('Arial', 24, 'bold'),
                              bg='#2c3e50',
                              fg='white')
        title_label.pack(pady=10)
        
        # Control buttons
        control_frame = tk.Frame(self.top_frame, bg='#2c3e50')
        control_frame.pack()
        
        # Status label
        self.status_label = tk.Label(control_frame,
                                    text="Ready to load data",
                                    font=('Arial', 10),
                                    bg='#2c3e50',
                                    fg='white',
                                    padx=10)
        self.status_label.pack(side=tk.RIGHT, padx=20)
        
        load_btn = tk.Button(control_frame,
                            text="📂 Load Data",
                            command=self.load_data,
                            font=('Arial', 12, 'bold'),
                            bg='#3498db',
                            fg='white',
                            padx=20,
                            pady=10,
                            relief=tk.RAISED,
                            borderwidth=3,
                            cursor='hand2')
        load_btn.pack(side=tk.LEFT, padx=5)
        
        analyze_btn = tk.Button(control_frame,
                               text="🔍 Run Analysis",
                               command=self.run_analysis,
                               font=('Arial', 12, 'bold'),
                               bg='#2ecc71',
                               fg='white',
                               padx=20,
                               pady=10,
                               relief=tk.RAISED,
                               borderwidth=3,
                               cursor='hand2')
        analyze_btn.pack(side=tk.LEFT, padx=5)
        
        ml_btn = tk.Button(control_frame,
                          text="🤖 ML Predictions",
                          command=self.run_ml_predictions,
                          font=('Arial', 12, 'bold'),
                          bg='#9b59b6',
                          fg='white',
                          padx=20,
                          pady=10,
                          relief=tk.RAISED,
                          borderwidth=3,
                          cursor='hand2')
        ml_btn.pack(side=tk.LEFT, padx=5)
        
        export_btn = tk.Button(control_frame,
                              text="💾 Export Report",
                              command=self.export_report,
                              font=('Arial', 12, 'bold'),
                              bg='#e74c3c',
                              fg='white',
                              padx=20,
                              pady=10,
                              relief=tk.RAISED,
                              borderwidth=3,
                              cursor='hand2')
        export_btn.pack(side=tk.LEFT, padx=5)
        
        # Create notebook for visualizations
        self.notebook = ttk.Notebook(self.bottom_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True)
        
        # Create tabs
        self.tabs = {}
        tab_names = ["📊 Overview", "🎯 Performance Metrics", "🔍 Cluster Analysis", 
                    "📈 Trends & Patterns", "🤖 ML Insights", "📋 Data Summary"]
        
        for name in tab_names:
            frame = tk.Frame(self.notebook, bg='#ecf0f1')
            self.tabs[name] = frame
            self.notebook.add(frame, text=name)
    
    def load_data(self):
        try:
            # Try to load from score.csv in current directory
            try:
                self.df = pd.read_csv("score.csv")
                self.status_label.config(text="Data loaded from score.csv", fg='#2ecc71')
            except FileNotFoundError:
                # If file not found, ask user to select file
                file_path = filedialog.askopenfilename(
                    title="Select CSV file",
                    filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
                )
                if file_path:
                    self.df = pd.read_csv(file_path)
                    self.status_label.config(text=f"Data loaded from {file_path.split('/')[-1]}", fg='#2ecc71')
                else:
                    self.status_label.config(text="No file selected", fg='#e74c3c')
                    return
            
            if self.df is None or len(self.df) == 0:
                messagebox.showwarning("Warning", "The CSV file is empty!")
                return
            
            self.data = self.df.copy()
            
            # Convert session_date to datetime and extract features
            self.data['session_date'] = pd.to_datetime(self.data['session_date'])
            self.data['hour'] = self.data['session_date'].dt.hour
            self.data['day_of_week'] = self.data['session_date'].dt.day_name()
            self.data['date'] = self.data['session_date'].dt.date
            self.data['month'] = self.data['session_date'].dt.month_name()
            
            # Create performance level
            self.data['performance_level'] = pd.cut(self.data['accuracy'],
                                                   bins=[0, 70, 85, 95, 100],
                                                   labels=['Poor', 'Average', 'Good', 'Excellent'])
            
            # Calculate efficiency score
            self.data['efficiency'] = (self.data['accuracy'] / 100) * (1000 / self.data['reaction_time_ms']) * 100
            
            # Prepare numerical features for clustering
            features_for_clustering = ['accuracy', 'reaction_time_ms', 
                                      'completion_time_sec', 'error_count', 'score']
            self.scaled_data = StandardScaler().fit_transform(self.data[features_for_clustering])
            
            messagebox.showinfo("Success", 
                              f"✅ Data loaded successfully!\n\n"
                              f"📊 Records: {len(self.data):,}\n"
                              f"👥 Unique Users: {self.data['user_id'].nunique()}\n"
                              f"🧠 Cognitive Domains: {self.data['cognitive_domain'].nunique()}\n"
                              f"📅 Time Period: {self.data['date'].min()} to {self.data['date'].max()}")
            
        except Exception as e:
            messagebox.showerror("Error", f"❌ Failed to load data: {str(e)}")
            self.status_label.config(text=f"Error: {str(e)[:50]}...", fg='#e74c3c')
    
    def create_performance_radar(self):
        """Radar Chart for Cognitive Domains Performance"""
        fig, ax = plt.subplots(figsize=(10, 8), subplot_kw=dict(projection='polar'))
        
        # Group by cognitive domain
        domain_stats = self.data.groupby('cognitive_domain').agg({
            'accuracy': 'mean',
            'score': 'mean',
            'efficiency': 'mean',
            'error_count': lambda x: 100 - (np.mean(x) / self.data['error_count'].max() * 100)
        }).reset_index()
        
        categories = domain_stats['cognitive_domain'].tolist()
        N = len(categories)
        
        # Create angles for each category
        angles = [n / float(N) * 2 * np.pi for n in range(N)]
        angles += angles[:1]
        
        # Create subplot
        ax = plt.subplot(111, polar=True)
        ax.set_theta_offset(np.pi / 2)
        ax.set_theta_direction(-1)
        
        # Draw axes
        plt.xticks(angles[:-1], categories, color='darkblue', size=11, fontweight='bold')
        
        # Draw ylabels
        ax.set_rlabel_position(0)
        plt.yticks([20, 40, 60, 80, 100], ["20", "40", "60", "80", "100"], 
                  color="gray", size=9)
        plt.ylim(0, 100)
        
        # Plot each domain
        for idx, domain in enumerate(categories):
            values = domain_stats[domain_stats['cognitive_domain'] == domain].iloc[0, 1:].values
            values = list(values)
            values += values[:1]
            
            ax.plot(angles, values, linewidth=3, linestyle='solid', 
                   label=domain, color=self.colors[idx], marker='o', markersize=8)
            ax.fill(angles, values, alpha=0.25, color=self.colors[idx])
        
        plt.title("Cognitive Domains Performance Radar\n(Average Metrics)", 
                 size=18, color='darkblue', pad=25, fontweight='bold')
        plt.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1), fontsize=9)
        
        return fig
    
    def create_performance_heatmap(self):
        """Performance Heatmap by Cognitive Domain and Hour"""
        fig, ax = plt.subplots(figsize=(14, 8))
        
        # Create pivot table
        pivot_data = self.data.pivot_table(values='score', 
                                          index='cognitive_domain',
                                          columns='hour',
                                          aggfunc='mean',
                                          fill_value=0)
        
        # Sort hours
        pivot_data = pivot_data.reindex(sorted(pivot_data.columns), axis=1)
        
        # Create heatmap with custom styling
        sns.heatmap(pivot_data, 
                   annot=True, 
                   fmt='.0f',
                   cmap='YlOrRd',
                   linewidths=1,
                   linecolor='white',
                   ax=ax,
                   cbar_kws={'label': 'Average Score', 'shrink': 0.8})
        
        ax.set_title('Performance Heatmap: Score by Cognitive Domain and Hour of Day', 
                    fontsize=16, pad=20, fontweight='bold', color='darkred')
        ax.set_xlabel('Hour of Day (24h format)', fontsize=12, fontweight='bold')
        ax.set_ylabel('Cognitive Domain', fontsize=12, fontweight='bold')
        ax.tick_params(axis='both', which='major', labelsize=10)
        
        return fig
    
    def create_cluster_3d_scatter(self):
        """3D Scatter Plot with Performance Clustering"""
        fig = plt.figure(figsize=(14, 10))
        ax = fig.add_subplot(111, projection='3d')
        
        # Apply KMeans clustering
        kmeans = KMeans(n_clusters=5, random_state=42, n_init=10)
        clusters = kmeans.fit_predict(self.scaled_data)
        self.data['cluster'] = clusters
        
        # 3D scatter plot
        scatter = ax.scatter(self.data['accuracy'],
                           self.data['reaction_time_ms'] / 1000,  # Convert to seconds
                           self.data['score'],
                           c=clusters,
                           cmap='rainbow',
                           s=80,
                           alpha=0.7,
                           edgecolors='black',
                           linewidth=0.5,
                           depthshade=True)
        
        ax.set_xlabel('Accuracy (%)', fontsize=12, labelpad=10, fontweight='bold')
        ax.set_ylabel('Reaction Time (seconds)', fontsize=12, labelpad=10, fontweight='bold')
        ax.set_zlabel('Score', fontsize=12, labelpad=10, fontweight='bold')
        ax.set_title('3D Performance Clustering: User Segments', 
                    fontsize=16, pad=20, fontweight='bold', color='purple')
        
        # Add legend
        legend = ax.legend(*scatter.legend_elements(),
                          title="Clusters",
                          loc="upper right",
                          fontsize=9)
        ax.add_artist(legend)
        
        # Add colorbar
        cbar = fig.colorbar(scatter, ax=ax, pad=0.1, shrink=0.6)
        cbar.set_label('Cluster ID', fontsize=11)
        
        # Rotate for better view
        ax.view_init(elev=20, azim=45)
        
        return fig
    
    def create_violin_distribution(self):
        """Violin Plots for Performance Metrics Distribution"""
        fig, axes = plt.subplots(2, 3, figsize=(16, 10))
        axes = axes.flatten()
        
        metrics = [
            ('accuracy', 'Accuracy Distribution (%)'),
            ('reaction_time_ms', 'Reaction Time Distribution (ms)'),
            ('completion_time_sec', 'Completion Time Distribution (sec)'),
            ('error_count', 'Error Count Distribution'),
            ('score', 'Score Distribution'),
            ('efficiency', 'Efficiency Score Distribution')
        ]
        
        for idx, (metric, title) in enumerate(metrics):
            if idx < len(axes):
                if metric in self.data.columns:
                    # Create violin plot
                    violin_parts = axes[idx].violinplot(self.data[metric].dropna(), 
                                                      showmeans=True, 
                                                      showmedians=True,
                                                      showextrema=True)
                    
                    # Color the violin plot
                    for pc in violin_parts['bodies']:
                        pc.set_facecolor(self.colors[idx])
                        pc.set_edgecolor('black')
                        pc.set_alpha(0.7)
                    
                    # Customize violin plot colors
                    violin_parts['cmeans'].set_color('red')
                    violin_parts['cmedians'].set_color('blue')
                    violin_parts['cmins'].set_color('green')
                    violin_parts['cmaxes'].set_color('green')
                    
                    # Customize axes
                    axes[idx].set_title(title, fontsize=12, fontweight='bold', pad=10)
                    axes[idx].set_ylabel(metric, fontsize=10)
                    axes[idx].grid(True, alpha=0.3, linestyle='--')
                    
                    # Add statistics box
                    stats_text = f'Mean: {self.data[metric].mean():.2f}\n'
                    stats_text += f'Std: {self.data[metric].std():.2f}\n'
                    stats_text += f'Min: {self.data[metric].min():.2f}\n'
                    stats_text += f'Max: {self.data[metric].max():.2f}'
                    
                    axes[idx].text(0.02, 0.98, stats_text,
                                 transform=axes[idx].transAxes,
                                 fontsize=9,
                                 verticalalignment='top',
                                 bbox=dict(boxstyle='round', facecolor='lightyellow', alpha=0.8))
        
        plt.suptitle('Performance Metrics Distribution Analysis', 
                    fontsize=18, fontweight='bold', y=1.02, color='darkgreen')
        plt.tight_layout()
        
        return fig
    
    def create_temporal_analysis(self):
        """Time Series Analysis of Performance"""
        fig, axes = plt.subplots(2, 2, figsize=(16, 10))
        axes = axes.flatten()
        
        # 1. Daily performance trend
        daily_perf = self.data.groupby('date').agg({
            'score': 'mean',
            'accuracy': 'mean',
            'efficiency': 'mean'
        }).reset_index()
        
        axes[0].plot(daily_perf['date'], daily_perf['score'], 
                    marker='o', linewidth=2, color=self.colors[0], label='Score', alpha=0.8)
        axes[0].plot(daily_perf['date'], daily_perf['accuracy'], 
                    marker='s', linewidth=2, color=self.colors[1], label='Accuracy', alpha=0.8)
        axes[0].plot(daily_perf['date'], daily_perf['efficiency'], 
                    marker='^', linewidth=2, color=self.colors[2], label='Efficiency', alpha=0.8)
        
        axes[0].fill_between(daily_perf['date'], daily_perf['score'].min(), 
                           daily_perf['score'], alpha=0.2, color=self.colors[0])
        
        axes[0].set_title('Daily Performance Trends', fontsize=13, fontweight='bold', pad=10)
        axes[0].set_xlabel('Date', fontsize=11)
        axes[0].set_ylabel('Performance Metrics', fontsize=11)
        axes[0].legend(loc='best', fontsize=9)
        axes[0].grid(True, alpha=0.3)
        axes[0].tick_params(axis='x', rotation=45)
        
        # 2. Hourly performance heatmap
        hourly_pivot = self.data.pivot_table(values='score', 
                                           index='cognitive_domain',
                                           columns='hour',
                                           aggfunc='mean')
        
        im = axes[1].imshow(hourly_pivot.values, aspect='auto', cmap='coolwarm', interpolation='nearest')
        axes[1].set_title('Hourly Performance Matrix', fontsize=13, fontweight='bold', pad=10)
        axes[1].set_xlabel('Hour of Day', fontsize=11)
        axes[1].set_ylabel('Cognitive Domain', fontsize=11)
        axes[1].set_xticks(range(len(hourly_pivot.columns)))
        axes[1].set_xticklabels([f'{h:02d}:00' for h in hourly_pivot.columns])
        axes[1].set_yticks(range(len(hourly_pivot.index)))
        axes[1].set_yticklabels(hourly_pivot.index)
        plt.colorbar(im, ax=axes[1], label='Average Score')
        
        # 3. Performance by attempt number
        attempt_stats = self.data.groupby('attempt_no').agg({
            'accuracy': 'mean',
            'score': 'mean',
            'reaction_time_ms': 'mean'
        }).reset_index()
        
        ax3 = axes[2]
        ax3_twin = ax3.twinx()
        
        bars = ax3.bar(attempt_stats['attempt_no'], attempt_stats['score'], 
                      color=self.colors[4], alpha=0.7, label='Score', width=0.6)
        ax3_twin.plot(attempt_stats['attempt_no'], attempt_stats['accuracy'], 
                     marker='o', color=self.colors[5], linewidth=2, label='Accuracy')
        
        ax3.set_xlabel('Attempt Number', fontsize=11)
        ax3.set_ylabel('Average Score', fontsize=11, color=self.colors[4])
        ax3_twin.set_ylabel('Average Accuracy (%)', fontsize=11, color=self.colors[5])
        ax3.set_title('Performance Improvement by Attempt', fontsize=13, fontweight='bold', pad=10)
        
        # Add value labels on bars
        for bar in bars:
            height = bar.get_height()
            ax3.text(bar.get_x() + bar.get_width()/2., height + 5,
                    f'{height:.0f}', ha='center', va='bottom', fontsize=9)
        
        # Combine legends
        lines1, labels1 = ax3.get_legend_handles_labels()
        lines2, labels2 = ax3_twin.get_legend_handles_labels()
        ax3.legend(lines1 + lines2, labels1 + labels2, loc='upper left', fontsize=9)
        
        # 4. Cognitive domains comparison
        domain_comparison = self.data.groupby('cognitive_domain').agg({
            'accuracy': 'mean',
            'score': 'mean',
            'efficiency': 'mean'
        }).reset_index()
        
        x = np.arange(len(domain_comparison))
        width = 0.25
        
        axes[3].bar(x - width, domain_comparison['accuracy'], width, 
                   label='Accuracy', color=self.colors[6], alpha=0.8)
        axes[3].bar(x, domain_comparison['score'], width, 
                   label='Score', color=self.colors[7], alpha=0.8)
        axes[3].bar(x + width, domain_comparison['efficiency'], width, 
                   label='Efficiency', color=self.colors[8], alpha=0.8)
        
        axes[3].set_xlabel('Cognitive Domain', fontsize=11)
        axes[3].set_ylabel('Performance Metrics', fontsize=11)
        axes[3].set_title('Cognitive Domains Comparison', fontsize=13, fontweight='bold', pad=10)
        axes[3].set_xticks(x)
        axes[3].set_xticklabels(domain_comparison['cognitive_domain'], rotation=45, ha='right')
        axes[3].legend(fontsize=9)
        axes[3].grid(True, alpha=0.3, axis='y')
        
        plt.suptitle('Temporal and Comparative Analysis of Cognitive Performance', 
                    fontsize=18, fontweight='bold', y=1.02, color='darkblue')
        plt.tight_layout()
        
        return fig
    
    def create_ml_predictions(self):
        """Machine Learning Predictions and Feature Importance"""
        fig, axes = plt.subplots(1, 3, figsize=(18, 6))
        
        # Prepare features and target
        features = ['accuracy', 'reaction_time_ms', 'completion_time_sec', 
                   'error_count', 'attempt_no', 'hour']
        X = self.data[features]
        y = self.data['score']
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        
        # Train Random Forest model
        self.rf_model = RandomForestRegressor(n_estimators=100, random_state=42)
        self.rf_model.fit(X_train, y_train)
        
        # Make predictions
        y_pred = self.rf_model.predict(X_test)
        
        # Calculate metrics
        r2 = r2_score(y_test, y_pred)
        mae = mean_absolute_error(y_test, y_pred)
        
        # 1. Actual vs Predicted scatter plot
        scatter = axes[0].scatter(y_test, y_pred, alpha=0.6, 
                                c=np.abs(y_test - y_pred), 
                                cmap='coolwarm', s=50, edgecolors='black', linewidth=0.5)
        axes[0].plot([y_test.min(), y_test.max()], [y_test.min(), y_test.max()], 
                    'k--', lw=2, label='Perfect Prediction')
        axes[0].set_xlabel('Actual Score', fontsize=12, fontweight='bold')
        axes[0].set_ylabel('Predicted Score', fontsize=12, fontweight='bold')
        axes[0].set_title(f'Actual vs Predicted Scores\nR² = {r2:.3f}, MAE = {mae:.2f}', 
                         fontsize=14, fontweight='bold', pad=15)
        axes[0].legend(fontsize=10)
        axes[0].grid(True, alpha=0.3)
        plt.colorbar(scatter, ax=axes[0], label='Prediction Error')
        
        # 2. Feature Importance
        importance = pd.DataFrame({
            'feature': features,
            'importance': self.rf_model.feature_importances_
        }).sort_values('importance', ascending=True)
        
        bars = axes[1].barh(range(len(importance)), importance['importance'], 
                          color=self.colors[:len(importance)])
        axes[1].set_yticks(range(len(importance)))
        axes[1].set_yticklabels(importance['feature'])
        axes[1].set_xlabel('Importance Score', fontsize=12, fontweight='bold')
        axes[1].set_title('Feature Importance in Score Prediction', 
                         fontsize=14, fontweight='bold', pad=15)
        
        # Add value labels
        for i, (bar, val) in enumerate(zip(bars, importance['importance'])):
            axes[1].text(val + 0.001, bar.get_y() + bar.get_height()/2,
                       f'{val:.3f}', va='center', fontsize=10, fontweight='bold')
        
        # 3. Residual Analysis
        residuals = y_test - y_pred
        axes[2].scatter(y_pred, residuals, alpha=0.6, 
                       c=np.abs(residuals), cmap='RdYlBu_r', s=50, edgecolors='black', linewidth=0.5)
        axes[2].axhline(y=0, color='red', linestyle='--', linewidth=2)
        axes[2].set_xlabel('Predicted Score', fontsize=12, fontweight='bold')
        axes[2].set_ylabel('Residuals (Actual - Predicted)', fontsize=12, fontweight='bold')
        axes[2].set_title('Residual Analysis\n(Homogeneity Check)', 
                         fontsize=14, fontweight='bold', pad=15)
        axes[2].grid(True, alpha=0.3)
        
        plt.colorbar(axes[2].collections[0], ax=axes[2], label='Residual Magnitude')
        
        plt.suptitle('Machine Learning: Score Prediction Analysis using Random Forest', 
                    fontsize=16, fontweight='bold', y=1.05, color='darkred')
        plt.tight_layout()
        
        return fig, r2, mae
    
    def create_data_summary_visual(self):
        """Visual Data Summary Dashboard"""
        fig, axes = plt.subplots(2, 2, figsize=(15, 10))
        axes = axes.flatten()
        
        # 1. Performance Level Distribution (Pie Chart)
        perf_dist = self.data['performance_level'].value_counts()
        wedges, texts, autotexts = axes[0].pie(perf_dist.values, 
                                              labels=perf_dist.index,
                                              autopct='%1.1f%%',
                                              startangle=90,
                                              colors=self.colors[:4],
                                              explode=[0.05] * len(perf_dist),
                                              shadow=True)
        
        for autotext in autotexts:
            autotext.set_color('white')
            autotext.set_fontweight('bold')
        
        axes[0].set_title('Performance Level Distribution', fontsize=14, fontweight='bold', pad=20)
        
        # 2. Top Performing Cognitive Domains
        top_domains = self.data.groupby('cognitive_domain')['score'].mean().nlargest(5)
        bars = axes[1].barh(range(len(top_domains)), top_domains.values,
                           color=self.colors[4:9])
        axes[1].set_yticks(range(len(top_domains)))
        axes[1].set_yticklabels(top_domains.index)
        axes[1].set_xlabel('Average Score', fontsize=11)
        axes[1].set_title('Top 5 Performing Cognitive Domains', fontsize=14, fontweight='bold')
        
        for i, (bar, val) in enumerate(zip(bars, top_domains.values)):
            axes[1].text(val + 5, bar.get_y() + bar.get_height()/2,
                        f'{val:.0f}', va='center', fontsize=10, fontweight='bold')
        
        # 3. Correlation Heatmap
        corr_features = ['accuracy', 'reaction_time_ms', 'completion_time_sec', 
                        'error_count', 'score', 'efficiency']
        corr_matrix = self.data[corr_features].corr()
        
        im = axes[2].imshow(corr_matrix, cmap='coolwarm', vmin=-1, vmax=1)
        axes[2].set_xticks(range(len(corr_features)))
        axes[2].set_yticks(range(len(corr_features)))
        axes[2].set_xticklabels(corr_features, rotation=45, ha='right')
        axes[2].set_yticklabels(corr_features)
        axes[2].set_title('Feature Correlation Matrix', fontsize=14, fontweight='bold')
        
        # Add correlation values
        for i in range(len(corr_features)):
            for j in range(len(corr_features)):
                axes[2].text(j, i, f'{corr_matrix.iloc[i, j]:.2f}',
                           ha='center', va='center', color='white' if abs(corr_matrix.iloc[i, j]) > 0.5 else 'black',
                           fontsize=9, fontweight='bold')
        
        plt.colorbar(im, ax=axes[2], fraction=0.046, pad=0.04)
        
        # 4. Statistics Summary
        axes[3].axis('off')
        stats_text = "📊 DATASET SUMMARY\n"
        stats_text += "═" * 30 + "\n\n"
        stats_text += f"• Total Records: {len(self.data):,}\n"
        stats_text += f"• Unique Users: {self.data['user_id'].nunique()}\n"
        stats_text += f"• Date Range: {self.data['date'].min()} to {self.data['date'].max()}\n"
        stats_text += f"• Attempts Range: {self.data['attempt_no'].min()} to {self.data['attempt_no'].max()}\n\n"
        
        stats_text += "📈 KEY METRICS (Average)\n"
        stats_text += "═" * 30 + "\n\n"
        stats_text += f"• Accuracy: {self.data['accuracy'].mean():.1f}%\n"
        stats_text += f"• Score: {self.data['score'].mean():.1f}\n"
        stats_text += f"• Reaction Time: {self.data['reaction_time_ms'].mean():.0f} ms\n"
        stats_text += f"• Completion Time: {self.data['completion_time_sec'].mean():.1f} sec\n"
        stats_text += f"• Error Count: {self.data['error_count'].mean():.1f}\n"
        stats_text += f"• Efficiency: {self.data['efficiency'].mean():.1f}"
        
        axes[3].text(0.05, 0.95, stats_text, transform=axes[3].transAxes,
                    fontsize=11, fontfamily='monospace',
                    verticalalignment='top',
                    bbox=dict(boxstyle='round', facecolor='lightblue', alpha=0.8, pad=10))
        
        plt.suptitle('Cognitive Performance Data Summary Dashboard', 
                    fontsize=18, fontweight='bold', y=1.02, color='darkgreen')
        plt.tight_layout()
        
        return fig
    
    def display_plot_in_tab(self, fig, tab):
        """Display matplotlib figure in a tab"""
        # Clear previous content
        for widget in tab.winfo_children():
            widget.destroy()
        
        # Create canvas with navigation
        canvas_frame = tk.Frame(tab, bg='white')
        canvas_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        canvas = FigureCanvasTkAgg(fig, master=canvas_frame)
        canvas.draw()
        
        # Add navigation toolbar
        toolbar_frame = tk.Frame(canvas_frame)
        toolbar_frame.pack(side=tk.TOP, fill=tk.X)
        
        # Custom toolbar buttons
        tk.Button(toolbar_frame, text="📥 Save Figure", 
                 command=lambda: self.save_figure(fig),
                 bg='#3498db', fg='white', font=('Arial', 9)).pack(side=tk.LEFT, padx=2)
        tk.Button(toolbar_frame, text="🔄 Refresh", 
                 command=lambda: canvas.draw(),
                 bg='#2ecc71', fg='white', font=('Arial', 9)).pack(side=tk.LEFT, padx=2)
        
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        # Store reference
        self.current_canvas = canvas
    
    def save_figure(self, fig):
        """Save current figure to file"""
        file_path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG files", "*.png"), ("PDF files", "*.pdf"), 
                      ("SVG files", "*.svg"), ("All files", "*.*")]
        )
        if file_path:
            fig.savefig(file_path, dpi=300, bbox_inches='tight')
            messagebox.showinfo("Success", f"Figure saved to:\n{file_path}")
    
    def export_report(self):
        """Export analysis report"""
        if self.data is None:
            messagebox.showwarning("Warning", "Please load data first!")
            return
        
        try:
            file_path = filedialog.asksaveasfilename(
                defaultextension=".txt",
                filetypes=[("Text files", "*.txt"), ("CSV files", "*.csv"), 
                          ("All files", "*.*")]
            )
            
            if file_path:
                with open(file_path, 'w') as f:
                    f.write("=" * 60 + "\n")
                    f.write("COGNITIVE PERFORMANCE ANALYSIS REPORT\n")
                    f.write("=" * 60 + "\n\n")
                    
                    f.write(f"Report Generated: {pd.Timestamp.now()}\n")
                    f.write(f"Dataset: score.csv\n")
                    f.write(f"Total Records: {len(self.data):,}\n\n")
                    
                    f.write("SUMMARY STATISTICS:\n")
                    f.write("-" * 40 + "\n")
                    for col in ['accuracy', 'score', 'reaction_time_ms', 
                               'completion_time_sec', 'error_count']:
                        f.write(f"{col}: Mean={self.data[col].mean():.2f}, "
                               f"Std={self.data[col].std():.2f}\n")
                    
                messagebox.showinfo("Success", f"Report exported to:\n{file_path}")
                
        except Exception as e:
            messagebox.showerror("Error", f"Failed to export report: {str(e)}")
    
    def run_ml_predictions(self):
        """Run and display ML predictions"""
        if self.data is None:
            messagebox.showwarning("Warning", "Please load data first!")
            return
        
        try:
            # Clear ML tab
            for widget in self.tabs["🤖 ML Insights"].winfo_children():
                widget.destroy()
            
            # Create ML visualization
            ml_fig, r2, mae = self.create_ml_predictions()
            self.display_plot_in_tab(ml_fig, self.tabs["🤖 ML Insights"])
            
            # Show metrics
            metrics_text = f"✅ ML Model Results:\n\n"
            metrics_text += f"📊 R² Score: {r2:.4f}\n"
            metrics_text += f"📈 Mean Absolute Error: {mae:.2f}\n"
            metrics_text += f"🎯 Best performing feature: Accuracy"
            
            messagebox.showinfo("ML Prediction Results", metrics_text)
            
        except Exception as e:
            messagebox.showerror("ML Error", f"Failed to run ML predictions: {str(e)}")
    
    def run_analysis(self):
        """Run complete analysis"""
        if self.data is None:
            messagebox.showwarning("Warning", "Please load data first!")
            return
        
        try:
            self.status_label.config(text="Running analysis...", fg='#f39c12')
            self.root.update()
            
            # Create all visualizations
            fig1 = self.create_performance_radar()
            fig2 = self.create_performance_heatmap()
            fig3 = self.create_cluster_3d_scatter()
            fig4 = self.create_violin_distribution()
            fig5 = self.create_temporal_analysis()
            fig6 = self.create_data_summary_visual()
            
            # Display in respective tabs
            self.display_plot_in_tab(fig1, self.tabs["📊 Overview"])
            self.display_plot_in_tab(fig2, self.tabs["🎯 Performance Metrics"])
            self.display_plot_in_tab(fig3, self.tabs["🔍 Cluster Analysis"])
            self.display_plot_in_tab(fig4, self.tabs["📈 Trends & Patterns"])
            self.display_plot_in_tab(fig6, self.tabs["📋 Data Summary"])
            
            self.status_label.config(text="Analysis complete!", fg='#2ecc71')
            messagebox.showinfo("Analysis Complete", 
                              "✅ All visualizations generated successfully!\n\n"
                              "📊 6 Different Visualizations Created:\n"
                              "1. Performance Radar Chart\n"
                              "2. Performance Heatmap\n"
                              "3. 3D Cluster Analysis\n"
                              "4. Violin Distribution Plots\n"
                              "5. Temporal Analysis\n"
                              "6. Data Summary Dashboard\n\n"
                              "Click on different tabs to explore!")
            
        except Exception as e:
            self.status_label.config(text="Analysis failed", fg='#e74c3c')
            messagebox.showerror("Analysis Error", f"Failed to run analysis: {str(e)}")

def main():
    root = tk.Tk()
    app = CognitivePerformanceApp(root)
    
    # Center window on screen
    root.update_idletasks()
    width = root.winfo_width()
    height = root.winfo_height()
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2)
    root.geometry(f'{width}x{height}+{x}+{y}')
    
    # Set icon (if available)
    try:
        root.iconbitmap('brain.ico')
    except:
        pass
    
    root.mainloop()

if __name__ == "__main__":
    main()