"""
JS-level fingerprint patches applied after driver creation.
"""
from selenium.webdriver import Chrome


_STEALTH_JS = r"""
Object.defineProperty(navigator, 'webdriver', {get: () => undefined});

['cdc_adoQpoasnfa76pfcZLmcfl_Array',
 'cdc_adoQpoasnfa76pfcZLmcfl_Promise',
 'cdc_adoQpoasnfa76pfcZLmcfl_Symbol'
].forEach(k => { try { delete window[k]; } catch(e) {} });

window.chrome = window.chrome || { runtime: {} };

(() => {
    const q = window.navigator.permissions.query;
    window.navigator.permissions.query = (p) =>
        p.name === 'notifications'
            ? Promise.resolve({ state: Notification.permission })
            : q(p);
})();

Object.defineProperty(window, 'outerWidth', { get: () => window.innerWidth + 16 });
Object.defineProperty(window, 'outerHeight', { get: () => window.innerHeight + 88 });
Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3, 4, 5] });
Object.defineProperty(navigator, 'languages', { get: () => ['en-IN', 'en-US', 'en'] });

(() => {
    const getParameter = WebGLRenderingContext.prototype.getParameter;
    WebGLRenderingContext.prototype.getParameter = function(param) {
        if (param === 37445) return 'Intel Inc.';
        if (param === 37446) return 'Intel Iris OpenGL Engine';
        return getParameter.call(this, param);
    };
})();
"""


def apply_stealth(driver: Chrome) -> None:
    try:
        driver.execute_cdp_cmd(
            "Page.addScriptToEvaluateOnNewDocument",
            {"source": _STEALTH_JS},
        )
    except Exception as e:
        print(f"[stealth] CDP inject failed: {e}")

    try:
        driver.execute_script(_STEALTH_JS)
    except Exception:
        pass