# Add Markov table visualization and HSMM timeline
with open('aiot-monkey-deterrence/app/streamlit_app.py', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Add HSMM history to session state initialization
old_session = '''    if "running" not in st.session_state:
        st.session_state.running = False
        st.session_state.evidence = []'''

new_session = '''    if "running" not in st.session_state:
        st.session_state.running = False
        st.session_state.evidence = []
        st.session_state.hsmm_history = []  # Track HSMM states over time'''

content = content.replace(old_session, new_session)

# 2. Add placeholders for Markov table and HSMM timeline
old_markov_tab = '''    with tab_markov:
        st_markov_viz = st.empty()
        st_pred_text = st.empty()'''

new_markov_tab = '''    with tab_markov:
        st_markov_table = st.empty()
        st_markov_viz = st.empty()
        st_pred_text = st.empty()
        st.markdown("---")
        st.markdown("**HSMM State Timeline**")
        st_hsmm_timeline = st.empty()'''

content = content.replace(old_markov_tab, new_markov_tab)

# 3. Reset HSMM history when starting
old_start = '''    if start_btn:
        st.session_state.running = True
        st.session_state.evidence = [] # Reset on new run'''

new_start = '''    if start_btn:
        st.session_state.running = True
        st.session_state.evidence = [] # Reset on new run
        st.session_state.hsmm_history = []  # Reset timeline'''

content = content.replace(old_start, new_start)

# 4. Add code to track HSMM states in the main loop (after decoder.decode)
old_decode = '''            curr_state_idx, alpha = decoder.decode(fused)
            curr_state = STATES[curr_state_idx]
            current_risk = risk_scorer.compute_risk(alpha, qt)'''

new_decode = '''            curr_state_idx, alpha = decoder.decode(fused)
            curr_state = STATES[curr_state_idx]
            current_risk = risk_scorer.compute_risk(alpha, qt)
            
            # Track HSMM state history
            st.session_state.hsmm_history.append({
                'time': time.time(),
                'state': curr_state,
                'state_idx': curr_state_idx,
                'confidence': np.max(alpha)
            })
            if len(st.session_state.hsmm_history) > 100:  # Keep last 100 samples
                st.session_state.hsmm_history.pop(0)'''

content = content.replace(old_decode, new_decode)

# 5. Add Markov transition table and HSMM timeline visualization in the Prediction tab
old_pred_viz = '''        # Tab 3: Prediction
        # Visualize the transition row for current state
        st_markov_viz.plotly_chart(create_markov_chain_viz(curr_state, mc.get_transition_matrix()), width='stretch', key=f"m_{time.time()}")
        
        # Get probable next path
        next_probs = np.dot(alpha, mc.get_transition_matrix())
        next_s = STATES[np.argmax(next_probs)]
        st_pred_text.markdown(f"**Forecast:** If '{curr_state}' continues, the most likely next state is **'{next_s}'** ({np.max(next_probs):.1%}).")'''

new_pred_viz = '''        # Tab 3: Prediction
        # Markov Transition Table
        trans_matrix = mc.get_transition_matrix()
        markov_df = pd.DataFrame(trans_matrix, index=STATES, columns=STATES)
        markov_df = markov_df.style.format("{:.2%}").background_gradient(cmap="Blues", axis=None)
        st_markov_table.dataframe(markov_df, width='stretch')
        
        # Visualize the transition row for current state
        st_markov_viz.plotly_chart(create_markov_chain_viz(curr_state, mc.get_transition_matrix()), width='stretch', key=f"m_{time.time()}")
        
        # Get probable next path
        next_probs = np.dot(alpha, mc.get_transition_matrix())
        next_s = STATES[np.argmax(next_probs)]
        st_pred_text.markdown(f"**Final Prediction:** If '{curr_state}' continues, the system predicts the next state will be **'{next_s}'** with {np.max(next_probs):.1%} probability.")
        
        # HSMM Timeline Visualization
        if len(st.session_state.hsmm_history) > 1:
            hist_df = pd.DataFrame(st.session_state.hsmm_history)
            hist_df['time_rel'] = hist_df['time'] - hist_df['time'].iloc[0]
            
            fig_timeline = px.line(hist_df, x='time_rel', y='state_idx', 
                                  title="HSMM State Evolution Over Time",
                                  labels={'time_rel': 'Time (seconds)', 'state_idx': 'State'},
                                  markers=True)
            fig_timeline.update_yaxes(ticktext=STATES, tickvals=list(range(5)))
            fig_timeline.update_layout(height=250, margin=dict(l=0,r=0,t=40,b=0))
            st_hsmm_timeline.plotly_chart(fig_timeline, width='stretch', key=f"hsmm_{time.time()}")'''

content = content.replace(old_pred_viz, new_pred_viz)

with open('aiot-monkey-deterrence/app/streamlit_app.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("Added Markov table and HSMM timeline visualization")
