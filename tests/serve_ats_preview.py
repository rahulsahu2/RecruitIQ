"""Launch the isolated ATS fixture for browser acceptance checks."""
import test_ats_inputs
import uvicorn

if __name__ == '__main__':
    uvicorn.run(test_ats_inputs.app, host='127.0.0.1', port=8017)
