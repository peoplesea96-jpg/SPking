import traceback
try:
    from modules import nlp_module
    r = nlp_module.analyze('uploads/1/cb602045-6708-425c-b958-2b7cbbc0f72b.mp4', 'general')
    print('결과 키:', list(r.keys()) if isinstance(r, dict) else type(r))
    print('transcript:', r.get('transcript','')[:100] if isinstance(r,dict) else 'N/A')
except Exception as e:
    traceback.print_exc()
