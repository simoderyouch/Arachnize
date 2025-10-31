# Task definitions registry - migrated from frontend/lib/workflow/task/Registry.tsx

TASK_REGISTRY = {
    "LAUNCH_BROWSER": {
        "label": "Launch Browser",
        "isEntryPoint": True,
        "inputs": [
            {
                "name": "Website Url",
                "type": "STRING",
                "helperText": "eg: https://www.google.com",
                "required": True,
                "hideHandle": True,
            }
        ],
        "outputs": [
            {
                "name": "Web page",
                "type": "BROWSE_INSTANCE",
            }
        ]
    },
    "PAGE_TO_HTML": {
        "label": "Get HTML",
        "inputs": [
            {
                "name": "Web page",
                "type": "BROWSE_INSTANCE",
                "required": True,
            }
        ],
        "outputs": [
            {
                "name": "Html",
                "type": "STRING",
            }
        ]
    },
    "EXTRACT_TEXT_FROM_ELEMENT": {
        "label": "Extract text from element",
        "inputs": [
            {
                "name": "Html",
                "type": "STRING",
                "required": True,
            },
            {
                "name": "Selector",
                "type": "STRING",
                "required": True,
                "helperText": "eg: .price",
            }
        ],
        "outputs": [
            {
                "name": "Extracted text",
                "type": "STRING",
            }
        ]
    },
    "FILL_INPUT": {
        "label": "Fill input",
        "inputs": [
            {
                "name": "Web page",
                "type": "BROWSE_INSTANCE",
                "required": True,
            },
            {
                "name": "Selector",
                "type": "STRING",
                "required": True,
                "helperText": "eg: input[type='email']",
            },
            {
                "name": "Value",
                "type": "STRING",
                "required": True,
            }
        ],
        "outputs": [
            {
                "name": "Web page",
                "type": "BROWSE_INSTANCE",
            }
        ]
    },
    "CLICK_ELEMENT": {
        "label": "Click element",
        "inputs": [
            {
                "name": "Web page",
                "type": "BROWSE_INSTANCE",
                "required": True,
            },
            {
                "name": "Selector",
                "type": "STRING",
                "required": True,
                "helperText": "eg: button[type='submit']",
            }
        ],
        "outputs": [
            {
                "name": "Web page",
                "type": "BROWSE_INSTANCE",
            }
        ]
    },
    "WAIT_FOR_ELEMENT": {
        "label": "Wait for element",
        "inputs": [
            {
                "name": "Web page",
                "type": "BROWSE_INSTANCE",
                "required": True,
            },
            {
                "name": "Selector",
                "type": "STRING",
                "required": True,
                "helperText": "eg: div.results",
            },
            {
                "name": "Visibility",
                "type": "SELECT",
                "required": True,
                "options": [
                    {"label": "Visible", "value": "visible"},
                    {"label": "Hidden", "value": "hidden"}
                ]
            }
        ],
        "outputs": [
            {
                "name": "Web page",
                "type": "BROWSE_INSTANCE",
            }
        ]
    },
    "NAVIGATE_URL": {
        "label": "Navigate to URL",
        "inputs": [
            {
                "name": "Web page",
                "type": "BROWSE_INSTANCE",
                "required": True,
            },
            {
                "name": "URL",
                "type": "STRING",
                "required": True,
                "helperText": "eg: https://example.com/page2",
            }
        ],
        "outputs": [
            {
                "name": "Web page",
                "type": "BROWSE_INSTANCE",
            }
        ]
    },
    "SCROLL_TO_ELEMENT": {
        "label": "Scroll to element",
        "inputs": [
            {
                "name": "Web page",
                "type": "BROWSE_INSTANCE",
                "required": True,
            },
            {
                "name": "Selector",
                "type": "STRING",
                "required": True,
                "helperText": "eg: #footer",
            }
        ],
        "outputs": [
            {
                "name": "Web page",
                "type": "BROWSE_INSTANCE",
            }
        ]
    },
    "DELIVER_VIA_WEBHOOK": {
        "label": "Deliver via webhook",
        "inputs": [
            {
                "name": "Target URL",
                "type": "STRING",
                "required": True,
                "helperText": "eg: https://hooks.zapier.com/...",
            },
            {
                "name": "Body",
                "type": "STRING",
                "required": True,
            }
        ],
        "outputs": []
    },
    "EXTRACT_DATA_WITH_AI": {
        "label": "Extract data with AI",
        "inputs": [
            {
                "name": "Html",
                "type": "STRING",
                "required": True,
            },
            {
                "name": "Prompt",
                "type": "STRING",
                "required": True,
                "helperText": "Describe what data to extract",
            },
            {
                "name": "Credential",
                "type": "CREDENTIAL",
                "required": True,
            }
        ],
        "outputs": [
            {
                "name": "Extracted data",
                "type": "STRING",
            }
        ]
    },
    "READ_PROPERTY_FROM_JSON": {
        "label": "Read property from JSON",
        "inputs": [
            {
                "name": "JSON",
                "type": "STRING",
                "required": True,
            },
            {
                "name": "Property name",
                "type": "STRING",
                "required": True,
                "helperText": "eg: data.items[0].name",
            }
        ],
        "outputs": [
            {
                "name": "Property value",
                "type": "STRING",
            }
        ]
    },
    "ADD_PROPERTY_TO_JSON": {
        "label": "Add property to JSON",
        "inputs": [
            {
                "name": "JSON",
                "type": "STRING",
                "required": True,
            },
            {
                "name": "Property name",
                "type": "STRING",
                "required": True,
                "helperText": "eg: metadata.timestamp",
            },
            {
                "name": "Property value",
                "type": "STRING",
                "required": True,
            }
        ],
        "outputs": [
            {
                "name": "Updated JSON",
                "type": "STRING",
            }
        ]
    }
}