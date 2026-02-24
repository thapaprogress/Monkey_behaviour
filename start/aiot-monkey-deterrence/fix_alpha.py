# Comprehensive fix for UnboundLocalError and add new features
with open('aiot-monkey-deterrence/app/streamlit_app.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Find and fix the initialization section
for i, line in enumerate(lines):
    # Add alpha initialization after other variable initializations
    if 'p_probs_disp = None' in line:
        lines.insert(i+1, '        alpha = np.ones(5) / 5  # Initialize with uniform distribution\n')
        break

# Fix the Dominant Probability line to include state name
for i, line in enumerate(lines):
    if 'Dominant Probability' in line and 'np.max(alpha)' in line:
        lines[i] = '            {"Metric": "Dominant Probability", "Value": f"{curr_state} ({np.max(alpha):.1%})"}\n'
        break

with open('aiot-monkey-deterrence/app/streamlit_app.py', 'w', encoding='utf-8') as f:
    f.writelines(lines)

print("Fixed UnboundLocalError and updated Dominant Probability")
