/**
 * KP Astrology — Frontend i18n Module
 * ====================================
 * Dynamic language switching for the KP Astrology web page.
 * Supports: English (en), Assamese (as), Bengali (bn), Hindi (hi)
 *
 * Features:
 *   - Loads translations from kp_i18n.json
 *   - Switches language without page reload
 *   - Updates all DOM elements with data-i18n attributes
 *   - Formats template strings with {placeholder} substitution
 *   - Persists language choice in localStorage
 *   - Fires 'kp:languageChanged' event for custom listeners
 *
 * Usage:
 *   <script src="/static/kp_i18n.js"></script>
 *   <script>
 *     KPI18n.init({ defaultLang: 'en' }).then(() => {
 *       // Page is ready with translations applied
 *     });
 *   </script>
 *
 * HTML:
 *   <h1 data-i18n="ui.page_title">KP Astrology</h1>
 *   <span data-i18n="ui.col_planet">Planet</span>
 *   <button data-i18n="ui.calculate">Calculate KP Chart</button>
 *
 * Dynamic content (JS):
 *   const text = KPI18n.t('ui.section_predictions');
 *   const msg = KPI18n.format('prediction_templates.positive_factor', {
 *     sub_lord: 'Venus', house: 7, meaning: 'marriage', event: 'Marriage'
 *   });
 *
 * @author Dhrubatara AI — KP Astrology Module
 * @version 1.0.0
 */

(function (global) {
    'use strict';

    // ═══════════════════════════════════════════════════════════
    // PRIVATE STATE
    // ═══════════════════════════════════════════════════════════

    const STORAGE_KEY = 'kp_astrology_lang';
    const SUPPORTED_LANGS = ['en', 'as', 'bn', 'hi'];
    const DEFAULT_LANG = 'en';

    let _dictionary = null;       // The full i18n JSON object
    let _currentLang = DEFAULT_LANG;
    let _isReady = false;
    let _initPromise = null;
    let _observers = [];          // MutationObserver instances
    let _eventListeners = {};     // Custom event listeners

    // ═══════════════════════════════════════════════════════════
    // UTILITY: DEEP GET FROM NESTED OBJECT
    // ═══════════════════════════════════════════════════════════

    /**
     * Get a nested value from an object using dot-notation path.
     * Example: deepGet(dict, 'ui.col_planet') → 'Planet'
     *
     * @param {Object} obj  - The object to traverse
     * @param {string} path - Dot-separated path (e.g., 'ui.page_title')
     * @returns {*} The value at the path, or undefined
     */
    function deepGet(obj, path) {
        if (!obj || !path) return undefined;
        const keys = path.split('.');
        let current = obj;
        for (let i = 0; i < keys.length; i++) {
            if (current == null || typeof current !== 'object') return undefined;
            current = current[keys[i]];
        }
        return current;
    }

    // ═══════════════════════════════════════════════════════════
    // UTILITY: TEMPLATE FORMATTING
    // ═══════════════════════════════════════════════════════════

    /**
     * Replace {placeholder} tokens in a template string with values.
     * Example: formatTemplate('Hello {name}!', { name: 'World' }) → 'Hello World!'
     *
     * @param {string} template - String with {key} placeholders
     * @param {Object} values   - Key-value pairs for substitution
     * @returns {string} Formatted string
     */
    function formatTemplate(template, values) {
        if (!template || !values) return template || '';
        return template.replace(/\{(\w+)\}/g, function (match, key) {
            return values.hasOwnProperty(key) ? String(values[key]) : match;
        });
    }

    // ═══════════════════════════════════════════════════════════
    // CORE: LOAD DICTIONARY
    // ═══════════════════════════════════════════════════════════

    /**
     * Load the i18n JSON dictionary from the server.
     * @param {string} [url='/static/kp_i18n.json'] - URL to the JSON file
     * @returns {Promise<Object>} The loaded dictionary
     */
    function loadDictionary(url) {
        url = url || '/static/kp_i18n.json';
        return fetch(url)
            .then(function (response) {
                if (!response.ok) {
                    throw new Error('Failed to load i18n dictionary: ' + response.status);
                }
                return response.json();
            })
            .then(function (data) {
                _dictionary = data;
                return data;
            });
    }

    // ═══════════════════════════════════════════════════════════
    // CORE: GET TRANSLATION
    // ═══════════════════════════════════════════════════════════

    /**
     * Get a translated string for the given key in the current language.
     *
     * The key uses dot-notation to navigate the dictionary.
     * The dictionary structure is: { section: { key: { en: '...', as: '...', ... } } }
     *
     * @param {string} key  - Dot-separated path (e.g., 'ui.page_title')
     * @param {string} [lang] - Override language (defaults to current)
     * @returns {string} Translated string, or the key itself if not found
     */
    function translate(key, lang) {
        lang = lang || _currentLang;
        if (!_dictionary) return key;

        const section = deepGet(_dictionary, key);
        if (!section) return key;

        // If the value is a string (flat key), return it directly
        if (typeof section === 'string') return section;

        // If it's an object with language keys, get the right language
        if (typeof section === 'object' && section !== null) {
            if (section.hasOwnProperty(lang)) {
                return section[lang];
            }
            // Fallback to English
            if (section.hasOwnProperty('en')) {
                return section['en'];
            }
        }

        return key;
    }

    /**
     * Get a translated template string and format it with values.
     *
     * @param {string} key    - Dot-separated path to the template
     * @param {Object} values - Key-value pairs for {placeholder} substitution
     * @param {string} [lang] - Override language
     * @returns {string} Formatted translated string
     */
    function format(key, values, lang) {
        const template = translate(key, lang);
        return formatTemplate(template, values);
    }

    // ═══════════════════════════════════════════════════════════
    // CORE: GET LOCALIZED ARRAYS
    // ═══════════════════════════════════════════════════════════

    /**
     * Get a localized array (e.g., zodiac signs, nakshatras, houses).
     *
     * @param {string} key  - Top-level key in the dictionary (e.g., 'zodiac_signs')
     * @param {string} [lang] - Override language
     * @returns {string[]} Array of translated strings
     */
    function getArray(key, lang) {
        lang = lang || _currentLang;
        if (!_dictionary || !_dictionary[key]) return [];
        return _dictionary[key][lang] || _dictionary[key]['en'] || [];
    }

    /**
     * Get a localized map/object (e.g., planets, house_meanings).
     *
     * @param {string} key  - Top-level key in the dictionary (e.g., 'planets')
     * @param {string} [lang] - Override language
     * @returns {Object} Map of English keys to localized values
     */
    function getMap(key, lang) {
        lang = lang || _currentLang;
        if (!_dictionary || !_dictionary[key]) return {};
        return _dictionary[key][lang] || _dictionary[key]['en'] || {};
    }

    // ═══════════════════════════════════════════════════════════
    // DOM UPDATING
    // ═══════════════════════════════════════════════════════════

    /**
     * Update all DOM elements that have data-i18n attributes.
     *
     * Supported attributes:
     *   data-i18n         - Replace textContent
     *   data-i18n-html    - Replace innerHTML
     *   data-i18n-title   - Replace title attribute
     *   data-i18n-placeholder - Replace placeholder attribute
     *   data-i18n-alt     - Replace alt attribute
     *   data-i18n-value   - Replace value attribute (for inputs)
     *
     * @param {string} [lang] - Language to apply
     * @param {HTMLElement} [root] - Root element to scan (default: document.body)
     */
    function updateDOM(lang, root) {
        lang = lang || _currentLang;
        root = root || document.body;

        // --- textContent ---
        var elements = root.querySelectorAll('[data-i18n]');
        for (var i = 0; i < elements.length; i++) {
            var el = elements[i];
            var key = el.getAttribute('data-i18n');
            if (key) {
                el.textContent = translate(key, lang);
            }
        }

        // --- innerHTML ---
        elements = root.querySelectorAll('[data-i18n-html]');
        for (i = 0; i < elements.length; i++) {
            el = elements[i];
            key = el.getAttribute('data-i18n-html');
            if (key) {
                el.innerHTML = translate(key, lang);
            }
        }

        // --- title ---
        elements = root.querySelectorAll('[data-i18n-title]');
        for (i = 0; i < elements.length; i++) {
            el = elements[i];
            key = el.getAttribute('data-i18n-title');
            if (key) {
                el.setAttribute('title', translate(key, lang));
            }
        }

        // --- placeholder ---
        elements = root.querySelectorAll('[data-i18n-placeholder]');
        for (i = 0; i < elements.length; i++) {
            el = elements[i];
            key = el.getAttribute('data-i18n-placeholder');
            if (key) {
                el.setAttribute('placeholder', translate(key, lang));
            }
        }

        // --- alt ---
        elements = root.querySelectorAll('[data-i18n-alt]');
        for (i = 0; i < elements.length; i++) {
            el = elements[i];
            key = el.getAttribute('data-i18n-alt');
            if (key) {
                el.setAttribute('alt', translate(key, lang));
            }
        }

        // --- value (for input/textarea) ---
        elements = root.querySelectorAll('[data-i18n-value]');
        for (i = 0; i < elements.length; i++) {
            el = elements[i];
            key = el.getAttribute('data-i18n-value');
            if (key) {
                el.value = translate(key, lang);
            }
        }

        // --- Update <html> lang attribute ---
        document.documentElement.setAttribute('lang', lang);
    }

    /**
     * Set up a MutationObserver to automatically apply translations
     * to dynamically added DOM elements.
     *
     * @param {HTMLElement} [root] - Root element to observe (default: document.body)
     */
    function observeDOM(root) {
        root = root || document.body;

        // Disconnect any existing observer on this root
        for (var i = _observers.length - 1; i >= 0; i--) {
            if (_observers[i].root === root) {
                _observers[i].observer.disconnect();
                _observers.splice(i, 1);
            }
        }

        var observer = new MutationObserver(function (mutations) {
            mutations.forEach(function (mutation) {
                if (mutation.type === 'childList') {
                    for (var j = 0; j < mutation.addedNodes.length; j++) {
                        var node = mutation.addedNodes[j];
                        if (node.nodeType === Node.ELEMENT_NODE) {
                            updateDOM(_currentLang, node);
                        }
                    }
                }
            });
        });

        observer.observe(root, { childList: true, subtree: true });
        _observers.push({ root: root, observer: observer });
    }

    // ═══════════════════════════════════════════════════════════
    // LANGUAGE SWITCHING
    // ═══════════════════════════════════════════════════════════

    /**
     * Switch the current language and update the entire page.
     * Saves the preference to localStorage.
     * Fires 'kp:languageChanged' event.
     *
     * @param {string} lang - Language code ('en', 'as', 'bn', 'hi')
     * @returns {boolean} True if switch was successful
     */
    function switchLanguage(lang) {
        if (SUPPORTED_LANGS.indexOf(lang) === -1) {
            console.warn('KPI18n: Unsupported language:', lang);
            return false;
        }

        if (lang === _currentLang) return true;

        _currentLang = lang;

        // Persist to localStorage
        try {
            localStorage.setItem(STORAGE_KEY, lang);
        } catch (e) {
            // localStorage may be unavailable (private browsing, etc.)
        }

        // Update all DOM elements
        updateDOM(lang);

        // Fire event for custom listeners
        fireEvent('languageChanged', { language: lang });

        // Also notify the server (optional, for session sync)
        notifyServer(lang);

        return true;
    }

    /**
     * Notify the server about the language change (syncs session).
     * Uses the existing Flask endpoint from lang_utils.py.
     *
     * @param {string} lang - Language code
     */
    function notifyServer(lang) {
        try {
            fetch('/set-language/' + lang, { method: 'GET', credentials: 'same-origin' })
                .catch(function () {
                    // Silently ignore — the frontend works independently
                });
        } catch (e) {
            // Silently ignore
        }
    }

    /**
     * Get the stored language preference from localStorage.
     * @returns {string|null} Language code or null if not set
     */
    function getStoredLanguage() {
        try {
            return localStorage.getItem(STORAGE_KEY);
        } catch (e) {
            return null;
        }
    }

    /**
     * Detect the browser's preferred language.
     * @returns {string} Best matching supported language code
     */
    function detectBrowserLanguage() {
        var navLang = (navigator.language || navigator.userLanguage || '').toLowerCase();
        // Direct match
        if (SUPPORTED_LANGS.indexOf(navLang) !== -1) return navLang;
        // Partial match (e.g., 'as-IN' → 'as')
        var short = navLang.split('-')[0];
        if (SUPPORTED_LANGS.indexOf(short) !== -1) return short;
        return DEFAULT_LANG;
    }

    // ═══════════════════════════════════════════════════════════
    // EVENT SYSTEM
    // ═══════════════════════════════════════════════════════════

    /**
     * Register a listener for a custom event.
     *
     * @param {string} eventName - Event name (e.g., 'languageChanged')
     * @param {Function} callback - Function to call when event fires
     */
    function on(eventName, callback) {
        if (!_eventListeners[eventName]) {
            _eventListeners[eventName] = [];
        }
        _eventListeners[eventName].push(callback);
    }

    /**
     * Remove a listener for a custom event.
     *
     * @param {string} eventName - Event name
     * @param {Function} callback - The callback to remove
     */
    function off(eventName, callback) {
        if (!_eventListeners[eventName]) return;
        _eventListeners[eventName] = _eventListeners[eventName].filter(function (cb) {
            return cb !== callback;
        });
    }

    /**
     * Fire a custom event to all registered listeners.
     *
     * @param {string} eventName - Event name
     * @param {Object} data      - Data to pass to listeners
     */
    function fireEvent(eventName, data) {
        if (!_eventListeners[eventName]) return;
        _eventListeners[eventName].forEach(function (callback) {
            try {
                callback(data);
            } catch (e) {
                console.error('KPI18n: Error in event listener for', eventName, e);
            }
        });
    }

    // ═══════════════════════════════════════════════════════════
    // INITIALIZATION
    // ═══════════════════════════════════════════════════════════

    /**
     * Initialize the i18n module.
     * Loads the dictionary, determines the initial language, and updates the DOM.
     *
     * @param {Object} [options]
     * @param {string} [options.defaultLang]  - Default language if none stored
     * @param {string} [options.dictUrl]      - URL to the JSON dictionary
     * @param {boolean} [options.observeDOM]  - Auto-translate dynamic content (default: true)
     * @returns {Promise} Resolves when initialization is complete
     */
    function init(options) {
        if (_initPromise) return _initPromise;

        options = options || {};

        _initPromise = loadDictionary(options.dictUrl)
            .then(function () {
                // Determine initial language
                var stored = getStoredLanguage();
                if (stored && SUPPORTED_LANGS.indexOf(stored) !== -1) {
                    _currentLang = stored;
                } else if (options.defaultLang && SUPPORTED_LANGS.indexOf(options.defaultLang) !== -1) {
                    _currentLang = options.defaultLang;
                } else {
                    _currentLang = detectBrowserLanguage();
                }

                // Apply translations to the page
                updateDOM(_currentLang);

                // Set up auto-translation for dynamic content
                if (options.observeDOM !== false) {
                    observeDOM();
                }

                _isReady = true;

                // Fire ready event
                fireEvent('ready', { language: _currentLang });

                return _currentLang;
            })
            .catch(function (err) {
                console.error('KPI18n: Initialization failed:', err);
                _isReady = true; // Mark as ready anyway so the page doesn't hang
                return _currentLang;
            });

        return _initPromise;
    }

    /**
     * Check if the i18n module is ready.
     * @returns {boolean}
     */
    function isReady() {
        return _isReady;
    }

    /**
     * Get the current language code.
     * @returns {string}
     */
    function getCurrentLanguage() {
        return _currentLang;
    }

    /**
     * Get the list of supported language codes.
     * @returns {string[]}
     */
    function getSupportedLanguages() {
        return SUPPORTED_LANGS.slice();
    }

    /**
     * Get language metadata (native name, flag) for all supported languages.
     * @returns {Object}
     */
    function getLanguageMeta() {
        if (!_dictionary || !_dictionary._meta || !_dictionary._meta.language_names) {
            return {};
        }
        return _dictionary._meta.language_names;
    }

    // ═══════════════════════════════════════════════════════════
    // PUBLIC API
    // ═══════════════════════════════════════════════════════════

    var KPI18n = {
        // Initialization
        init: init,
        isReady: isReady,

        // Translation
        t: translate,
        format: format,
        getArray: getArray,
        getMap: getMap,

        // Language management
        getCurrentLanguage: getCurrentLanguage,
        getSupportedLanguages: getSupportedLanguages,
        getLanguageMeta: getLanguageMeta,
        switchLanguage: switchLanguage,
        detectBrowserLanguage: detectBrowserLanguage,

        // DOM
        updateDOM: updateDOM,
        observeDOM: observeDOM,

        // Events
        on: on,
        off: off,

        // Constants
        SUPPORTED_LANGS: SUPPORTED_LANGS,
        DEFAULT_LANG: DEFAULT_LANG
    };

    // Expose to global scope
    global.KPI18n = KPI18n;

    // Also support CommonJS / AMD
    if (typeof module !== 'undefined' && module.exports) {
        module.exports = KPI18n;
    }
    if (typeof define === 'function' && define.amd) {
        define('KPI18n', [], function () { return KPI18n; });
    }

})(typeof window !== 'undefined' ? window : this);
