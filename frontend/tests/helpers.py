def query_param_values(app, key):
    """Normalize AppTest query-param values across supported Streamlit versions."""
    value = app.query_params.get(key)
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]
