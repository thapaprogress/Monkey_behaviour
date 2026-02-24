import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np
import os

# Create directory if not exists
os.makedirs('thesis/figures', exist_ok=True)

def set_academic_style():
    plt.style.use('default')
    plt.rcParams['font.family'] = 'serif'
    plt.rcParams['font.size'] = 12
    plt.rcParams['axes.titlesize'] = 14
    plt.rcParams['axes.labelsize'] = 12

def generate_soft_hard_classification():
    """Generates the Soft vs Hard classification comparison chart"""
    behaviors = ['Aggression', 'Feeding', 'Grooming', 'Transit', 'Vigilance']
    soft_probs = [0.15, 0.55, 0.20, 0.05, 0.05]
    hard_probs = [0, 1, 0, 0, 0]
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
    
    # Soft Classification
    bars1 = ax1.bar(behaviors, soft_probs, color=['#ff9999', '#66b3ff', '#99ff99', '#ffcc99', '#c2c2f0'])
    ax1.set_title('(a) Soft Classification (Probability Distribution)')
    ax1.set_ylim(0, 1.1)
    ax1.set_ylabel('Probability')
    ax1.grid(axis='y', linestyle='--', alpha=0.3)
    
    # Add text labels
    for bar in bars1:
        height = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width()/2., height,
                f'{height:.2f}',
                ha='center', va='bottom', fontsize=10)

    # Hard Classification
    bars2 = ax2.bar(behaviors, hard_probs, color=['#d3d3d3', '#0055ff', '#d3d3d3', '#d3d3d3', '#d3d3d3'])
    ax2.set_title('(b) Hard Classification (Argmax)')
    ax2.set_ylim(0, 1.1)
    ax2.grid(axis='y', linestyle='--', alpha=0.3)
    
    # Add text labels
    for bar in bars2:
        height = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width()/2., height,
                f'{height:.0f}',
                ha='center', va='bottom', fontsize=10)

    plt.tight_layout()
    plt.savefig('thesis/figures/soft_hard_classification.png', dpi=300, bbox_inches='tight')
    plt.close()
    print("Generated soft_hard_classification.png")

def generate_cnn_lstm_architecture():
    """Generates a block diagram of the CNN-LSTM Architecture"""
    fig, ax = plt.subplots(figsize=(14, 6))
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 6)
    ax.axis('off')
    
    # Colors
    c_input = '#e1f5fe'
    c_cnn = '#fff9c4'
    c_lstm = '#e8f5e9'
    c_output = '#fce4ec'
    
    # 1. Input Sequence
    rect_in = patches.FancyBboxPatch((0.5, 2), 2, 2, boxstyle="round,pad=0.1", fc=c_input, ec="black")
    ax.add_patch(rect_in)
    ax.text(1.5, 3, "Input Video\nClip\n(16 Frames)", ha='center', va='center', fontweight='bold')
    
    # Arrow
    ax.arrow(2.8, 3, 0.7, 0, head_width=0.15, head_length=0.2, fc='k', ec='k')
    
    # 2. ResNet18 (Feature Extractor)
    rect_cnn = patches.FancyBboxPatch((3.8, 1.5), 2.5, 3, boxstyle="round,pad=0.1", fc=c_cnn, ec="black")
    ax.add_patch(rect_cnn)
    ax.text(5.05, 3, "Spatial Encoder\n(ResNet18)\n\nEmbeddings:\n[16, 512]", ha='center', va='center', fontweight='bold')
    
    # Arrow
    ax.arrow(6.6, 3, 0.7, 0, head_width=0.15, head_length=0.2, fc='k', ec='k')

    # 3. BiLSTM (Temporal)
    rect_lstm = patches.FancyBboxPatch((7.6, 1.5), 2.5, 3, boxstyle="round,pad=0.1", fc=c_lstm, ec="black")
    ax.add_patch(rect_lstm)
    ax.text(8.85, 3, "Temporal Agg.\n(Bi-LSTM)\n\nHidden:\n[256]", ha='center', va='center', fontweight='bold')
    
    # Arrow
    ax.arrow(10.4, 3, 0.7, 0, head_width=0.15, head_length=0.2, fc='k', ec='k')
    
    # 4. Output (Softmax)
    rect_out = patches.FancyBboxPatch((11.4, 2), 2, 2, boxstyle="round,pad=0.1", fc=c_output, ec="black")
    ax.add_patch(rect_out)
    ax.text(12.4, 3, "Soft Output\n(Probability\nDistribution)", ha='center', va='center', fontweight='bold')
    
    # Labels
    ax.text(5.05, 1.0, "State A: Frame-level Features", ha='center', fontsize=10, style='italic')
    ax.text(8.85, 1.0, "State B: Sequence Modelling", ha='center', fontsize=10, style='italic')

    plt.tight_layout()
    plt.savefig('thesis/figures/cnn_lstm_architecture.png', dpi=300, bbox_inches='tight')
    plt.close()
    print("Generated cnn_lstm_architecture.png")

def generate_pose_schema():
    """Generates a 17-keypoint skeleton schematic"""
    fig, ax = plt.subplots(figsize=(8, 8))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis('off')
    ax.set_aspect('equal')
    
    # Define Keypoints (Simulated Monkey Pose - Sitting)
    kp = {
        'nose': (50, 85),
        'l_eye': (55, 90), 'r_eye': (45, 90),
        'l_ear': (60, 88), 'r_ear': (40, 88),
        'l_sho': (65, 70), 'r_sho': (35, 70),
        'l_elb': (75, 55), 'r_elb': (25, 55),
        'l_wri': (70, 40), 'r_wri': (30, 40),
        'l_hip': (55, 45), 'r_hip': (45, 45),
        'l_kne': (60, 25), 'r_kne': (40, 25),
        'l_ank': (65, 10), 'r_ank': (35, 10)
    }
    
    # Connections
    skeleton = [
        ('nose', 'l_eye'), ('nose', 'r_eye'), ('l_eye', 'l_ear'), ('r_eye', 'r_ear'), # Head
        ('l_ear', 'l_sho'), ('r_ear', 'r_sho'), # Neck area (approx)
        ('l_sho', 'r_sho'), ('l_sho', 'l_elb'), ('l_elb', 'l_wri'), # Left Arm
        ('r_sho', 'r_elb'), ('r_elb', 'r_wri'), # Right Arm
        ('l_sho', 'l_hip'), ('r_sho', 'r_hip'), ('l_hip', 'r_hip'), # Torso
        ('l_hip', 'l_kne'), ('l_kne', 'l_ank'), # Left Leg
        ('r_hip', 'r_kne'), ('r_kne', 'r_ank')  # Right Leg
    ]
    
    # Draw Lines
    for p1, p2 in skeleton:
        x_vals = [kp[p1][0], kp[p2][0]]
        y_vals = [kp[p1][1], kp[p2][1]]
        ax.plot(x_vals, y_vals, 'k-', linewidth=3, alpha=0.6, zorder=1)
        
    # Draw Points
    for name, (x, y) in kp.items():
        color = 'red' if 'nose' in name or 'eye' in name or 'ear' in name else \
                'green' if 'sho' in name or 'elb' in name or 'wri' in name else \
                'blue'
        ax.scatter(x, y, s=200, c=color, edgecolors='black', zorder=2)
        # ax.text(x+2, y, name, fontsize=8)

    ax.set_title("17-Keypoint COCO Topology (Adapted for Macaque)", fontsize=14, pad=20)
    
    # Legend
    legend_elements = [
        plt.Line2D([0], [0], marker='o', color='w', label='Head (0-4)', markerfacecolor='red', markersize=10, markeredgecolor='k'),
        plt.Line2D([0], [0], marker='o', color='w', label='Upper Body (5-10)', markerfacecolor='green', markersize=10, markeredgecolor='k'),
        plt.Line2D([0], [0], marker='o', color='w', label='Lower Body (11-16)', markerfacecolor='blue', markersize=10, markeredgecolor='k')
    ]
    ax.legend(handles=legend_elements, loc='upper right')

    plt.tight_layout()
    plt.savefig('thesis/figures/pose_keypoints_visualization.png', dpi=300, bbox_inches='tight')
    plt.close()
    print("Generated pose_keypoints_visualization.png")

def generate_yolo_schema():
    """Generates a schematic of YOLO detection"""
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.set_xlim(0, 640)
    ax.set_ylim(0, 480)
    ax.invert_yaxis() # Image coordinates
    
    # Background (simulated image)
    ax.set_facecolor('#f0f0f0')
    ax.text(320, 240, "[Actual Monkey Image Placeholder]", ha='center', va='center', color='#cccccc', fontsize=20, rotation=30)
    
    # Bounding Box
    rect = patches.Rectangle((200, 100), 240, 280, linewidth=3, edgecolor='#32CD32', facecolor='none')
    ax.add_patch(rect)
    
    # Label Background
    label_rect = patches.Rectangle((200, 70), 140, 30, linewidth=0, facecolor='#32CD32')
    ax.add_patch(label_rect)
    
    # Label Text
    ax.text(210, 92, "Monkey: 0.95", color='white', fontweight='bold', fontsize=12)
    
    # Grid lines to show "pixels" concept
    ax.grid(True, linestyle=':', alpha=0.3)
    ax.set_title("YOLOv8 Detection Output Schematic", fontsize=14)
    ax.set_xlabel("X (pixels)")
    ax.set_ylabel("Y (pixels)")

    plt.tight_layout()
    plt.savefig('thesis/figures/yolo_annotation_example.png', dpi=300, bbox_inches='tight')
    plt.close()
    print("Generated yolo_annotation_example.png")

if __name__ == "__main__":
    set_academic_style()
    generate_soft_hard_classification()
    generate_cnn_lstm_architecture()
    generate_pose_schema()
    generate_yolo_schema()
