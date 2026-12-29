from streamlit.testing.v1 import AppTest
a=AppTest.from_file('app.py',default_timeout=60).run()
print(a.error,a.exception,[m.value for m in a.metric])
assert not a.error and not a.exception
a.checkbox[0].check().run()
print([m.value for m in a.metric])
