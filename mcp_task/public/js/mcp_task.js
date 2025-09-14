/**
 * MCP Task - LLM MCP Chat Integration for ERPNext
 * Main JavaScript file for the chat interface
 */

console.log('MCP Task loaded');

// Global chat state
window.mcpChat = {
    isOpen: false,
    currentConversationId: null,
    messages: [],
    isLoading: false,
    initialized: false,
    toggling: false
};

// Initialize chat when page loads and when frappe is ready
$(document).ready(function() {
    // Wait for frappe to be available
    if (typeof frappe !== 'undefined') {
        initializeMCPChat();
    } else {
        // Poll for frappe availability
        var checkFrappe = setInterval(function() {
            if (typeof frappe !== 'undefined') {
                clearInterval(checkFrappe);
                initializeMCPChat();
            }
        }, 100);
    }
});

// Also initialize when frappe is ready (for single page app navigation)
if (typeof frappe !== 'undefined' && typeof frappe.ready === 'function') {
    frappe.ready(function() {
        if (!window.mcpChat.initialized) {
            initializeMCPChat();
        }
    });
}

// Hook into frappe app initialization
$(document).on('frappe:ready', function() {
    if (!window.mcpChat.initialized) {
        initializeMCPChat();
    }
});

// Re-initialize on route changes (for workspace navigation)
$(document).on('page-change', function() {
    setTimeout(function() {
        if (!$('#mcp-chat-fab').length) {
            addChatIconToNavbar();
            addChatIconToWorkspace();
        }
    }, 500);
});

/**
 * Initialize the MCP Chat system
 */
function initializeMCPChat() {
    if (window.mcpChat.initialized) {
        console.log('MCP Chat already initialized');
        return;
    }
    
    console.log('Initializing MCP Chat...');
    
    try {
        // Add chat icon to navbar and workspace
        addChatIconToNavbar();
        addChatIconToWorkspace();
        
        // Create chat widget
        createChatWidget();
        
        // Bind event handlers
        bindChatEvents();
        
        window.mcpChat.initialized = true;
        console.log('MCP Chat initialized successfully');
    } catch (error) {
        console.error('Error initializing MCP Chat:', error);
    }
}

/**
 * Add chat icon to the navbar
 */
function addChatIconToNavbar() {
    // Try multiple selectors for different Frappe layouts
    const navbarSelectors = [
        '.navbar-nav',
        '.navbar-right',
        '.nav.navbar-nav',
        '.navbar .nav',
        '.navbar-collapse .navbar-nav'
    ];
    
    let navbar = null;
    for (let selector of navbarSelectors) {
        navbar = $(selector);
        if (navbar.length) break;
    }
    
    // If no navbar found, try the main navbar container
    if (!navbar || !navbar.length) {
        navbar = $('.navbar');
        if (navbar.length) {
            // Create nav container if it doesn't exist
            if (!navbar.find('.navbar-nav').length) {
                navbar.append('<ul class="navbar-nav ml-auto"></ul>');
            }
            navbar = navbar.find('.navbar-nav');
        }
    }
    
    if (navbar && navbar.length && !$('#mcp-chat-toggle').length) {
        const chatIcon = `
            <li class="nav-item mcp-chat-nav-item">
                <a class="nav-link" href="#" id="mcp-chat-toggle" title="AI Assistant">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>
                        <circle cx="9" cy="10" r="1"/>
                        <circle cx="15" cy="10" r="1"/>
                        <path d="M9 14s1 1 3 1 3-1 3-1"/>
                    </svg>
                    <span class="badge badge-primary" id="mcp-chat-notification" style="display: none;">!</span>
                </a>
            </li>
        `;
        navbar.append(chatIcon);
    }
}

/**
 * Add chat icon to workspace footer (Frappe v14+ workspace layout)
 */
function addChatIconToWorkspace() {
    // Add to workspace footer if it exists
    const workspaceFooter = $('.workspace-footer');
    if (workspaceFooter.length && !$('#mcp-chat-workspace-toggle').length) {
        const chatButton = `
            <button class="btn btn-default btn-sm mr-2" id="mcp-chat-workspace-toggle" title="AI Assistant">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>
                    <circle cx="9" cy="10" r="1"/>
                    <circle cx="15" cy="10" r="1"/>
                    <path d="M9 14s1 1 3 1 3-1 3-1"/>
                </svg>
                <span class="hidden-xs">AI Assistant</span>
            </button>
        `;
        workspaceFooter.prepend(chatButton);
    }
    
    // Also add a floating action button for better accessibility
    if (!$('#mcp-chat-fab').length) {
        const fab = $(`
            <button id="mcp-chat-fab" class="mcp-chat-fab" title="AI Assistant" type="button">
                <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>
                    <circle cx="9" cy="10" r="1"/>
                    <circle cx="15" cy="10" r="1"/>
                    <path d="M9 14s1 1 3 1 3-1 3-1"/>
                </svg>
            </button>
        `);
        $('body').append(fab);
        console.log('FAB added to body');
    }
}

/**
 * Create the floating chat widget
 */
function createChatWidget() {
    console.log('Creating chat widget...');
    
    // Check if widget already exists
    if ($('#mcp-chat-widget').length) {
        console.log('Chat widget already exists');
        return;
    }
    
    const chatWidget = `
        <div id="mcp-chat-widget" class="mcp-chat-widget">
            <div class="mcp-chat-header">
                <h6>AI Assistant</h6>
                <button id="mcp-chat-close" class="btn btn-sm">×</button>
            </div>
            <div class="mcp-chat-messages" id="mcp-chat-messages">
                <div class="mcp-welcome-message">
                    <p>Hi! I'm your AI assistant. I can help you with:</p>
                    <ul>
                        <li>Creating and managing documents</li>
                        <li>Searching for information</li>
                        <li>Running reports</li>
                        <li>General ERPNext operations</li>
                    </ul>
                    <p>How can I help you today?</p>
                </div>
            </div>
            <div class="mcp-chat-input">
                <div class="input-group">
                    <input type="text" id="mcp-chat-input" class="form-control" placeholder="Type your message...">
                    <div class="input-group-append">
                        <button id="mcp-chat-send" class="btn btn-primary">Send</button>
                    </div>
                </div>
            </div>
        </div>
    `;
    
    // Add CSS styles first
    addChatStyles();
    
    // Append widget to body like Frappe does with pages
    $('body').append(chatWidget);
    
    // Initially hide the widget
    $('#mcp-chat-widget').hide();
    
    console.log('Chat widget created and appended to body');
}

/**
 * Add CSS styles for the chat widget
 */
function addChatStyles() {
    const styles = `
        <style>
            .mcp-chat-fab {
                position: fixed !important;
                bottom: 20px !important;
                right: 20px !important;
                width: 56px !important;
                height: 56px !important;
                background: #007bff !important;
                border-radius: 50% !important;
                display: flex !important;
                align-items: center !important;
                justify-content: center !important;
                cursor: pointer !important;
                box-shadow: 0 4px 12px rgba(0, 123, 255, 0.3) !important;
                z-index: 1040 !important;
                transition: all 0.3s ease !important;
                color: white !important;
                border: none !important;
            }
            
            .mcp-chat-fab:hover {
                background: #0056b3;
                transform: scale(1.1);
                box-shadow: 0 6px 16px rgba(0, 123, 255, 0.4);
            }
            
            .mcp-chat-widget {
                position: fixed !important;
                bottom: 90px !important;
                right: 20px !important;
                width: 350px !important;
                height: 500px !important;
                background: white !important;
                border: 1px solid #ddd !important;
                border-radius: 12px !important;
                box-shadow: 0 8px 25px rgba(0,0,0,0.15) !important;
                z-index: 1050 !important;
                flex-direction: column !important;
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif !important;
                visibility: hidden !important;
                opacity: 0 !important;
            }
            
            .mcp-chat-widget.show {
                display: flex !important;
                visibility: visible !important;
                opacity: 1 !important;
            }
            
            .mcp-chat-header {
                padding: 16px 20px;
                background: linear-gradient(135deg, #007bff, #0056b3);
                color: white;
                border-radius: 12px 12px 0 0;
                display: flex;
                justify-content: space-between;
                align-items: center;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            }
            
            .mcp-chat-header h6 {
                margin: 0;
                font-weight: 600;
                color: white;
            }
            
            .mcp-chat-header #mcp-chat-close {
                background: transparent;
                border: none;
                color: white;
                font-size: 20px;
                cursor: pointer;
                padding: 4px 8px;
                border-radius: 4px;
                transition: background-color 0.2s;
            }
            
            .mcp-chat-header #mcp-chat-close:hover {
                background: rgba(255,255,255,0.2);
            }
            
            .mcp-chat-messages {
                flex: 1;
                padding: 16px;
                overflow-y: auto;
                max-height: 360px;
            }
            
            .mcp-chat-input {
                padding: 12px 16px;
                border-top: 1px solid #ddd;
                border-radius: 0 0 8px 8px;
            }
            
            .mcp-message {
                margin-bottom: 12px;
            }
            
            .mcp-message-user {
                text-align: right;
            }
            
            .mcp-message-user .mcp-message-content {
                background: #007bff;
                color: white;
                padding: 8px 12px;
                border-radius: 12px 12px 4px 12px;
                display: inline-block;
                max-width: 80%;
                word-wrap: break-word;
            }
            
            .mcp-message-assistant .mcp-message-content {
                background: #f1f1f1;
                color: #333;
                padding: 8px 12px;
                border-radius: 12px 12px 12px 4px;
                display: inline-block;
                max-width: 80%;
                word-wrap: break-word;
            }
            
            .mcp-message-timestamp {
                font-size: 0.75em;
                color: #666;
                margin-top: 4px;
            }
            
            .mcp-welcome-message {
                background: #e7f3ff;
                padding: 12px;
                border-radius: 8px;
                border-left: 4px solid #007bff;
            }
            
            .mcp-welcome-message ul {
                margin: 8px 0;
                padding-left: 20px;
            }
            
            .mcp-loading {
                display: flex;
                align-items: center;
                color: #666;
            }
            
            .mcp-loading::after {
                content: '...';
                animation: mcp-dots 1.5s steps(5, end) infinite;
            }
            
            @keyframes mcp-dots {
                0%, 20% { color: rgba(0,0,0,0); text-shadow: .25em 0 0 rgba(0,0,0,0), .5em 0 0 rgba(0,0,0,0); }
                40% { color: #666; text-shadow: .25em 0 0 rgba(0,0,0,0), .5em 0 0 rgba(0,0,0,0); }
                60% { text-shadow: .25em 0 0 #666, .5em 0 0 rgba(0,0,0,0); }
                80%, 100% { text-shadow: .25em 0 0 #666, .5em 0 0 #666; }
            }
            
            @media (max-width: 768px) {
                .mcp-chat-widget {
                    width: calc(100vw - 20px);
                    height: calc(100vh - 80px);
                    bottom: 10px;
                    right: 10px;
                    left: 10px;
                    border-radius: 12px;
                }
                
                .mcp-chat-fab {
                    bottom: 10px;
                    right: 10px;
                    width: 50px;
                    height: 50px;
                }
                
                .mcp-chat-messages {
                    padding: 12px;
                }
                
                .mcp-chat-input {
                    padding: 12px;
                }
            }
            
            /* Integration with Frappe theme */
            .mcp-chat-nav-item .nav-link {
                display: flex;
                align-items: center;
                gap: 4px;
            }
            
            .mcp-chat-nav-item .nav-link:hover {
                background-color: rgba(0,0,0,0.05);
                border-radius: 4px;
            }
            
            /* Animation for chat widget */
            .mcp-chat-widget {
                transform: translateY(10px);
                opacity: 0;
                transition: all 0.2s ease-out;
            }
            
            .mcp-chat-widget.show {
                transform: translateY(0);
                opacity: 1;
            }
        </style>
    `;
    
    $('head').append(styles);
}

/**
 * Bind chat event handlers
 */
function bindChatEvents() {
    // Remove all previous handlers first
    $(document).off('click', '#mcp-chat-toggle');
    $(document).off('click', '#mcp-chat-workspace-toggle');  
    $(document).off('click', '#mcp-chat-fab');
    
    // Bind individual handlers to prevent conflicts
    $(document).on('click', '#mcp-chat-toggle', function(e) {
        console.log('Navbar chat icon clicked');
        handleChatToggle(e);
    });
    
    $(document).on('click', '#mcp-chat-workspace-toggle', function(e) {
        console.log('Workspace chat button clicked');
        handleChatToggle(e);
    });
    
    $(document).on('click', '#mcp-chat-fab', function(e) {
        console.log('FAB clicked');
        handleChatToggle(e);
    });
    
    // Close chat widget
    $(document).off('click', '#mcp-chat-close');
    $(document).on('click', '#mcp-chat-close', function(e) {
        e.preventDefault();
        e.stopPropagation();
        closeChatWidget();
        return false;
    });
    
    // Send message on Enter key
    $(document).off('keypress', '#mcp-chat-input');
    $(document).on('keypress', '#mcp-chat-input', function(e) {
        if (e.which === 13 && !e.shiftKey) {
            e.preventDefault();
            sendChatMessage();
        }
    });
    
    // Send message on button click
    $(document).off('click', '#mcp-chat-send');
    $(document).on('click', '#mcp-chat-send', function(e) {
        e.preventDefault();
        sendChatMessage();
    });
    
    // Close chat when clicking outside (temporarily disabled for debugging)
    /*
    $(document).on('click', function(e) {
        if (window.mcpChat.isOpen && 
            !window.mcpChat.toggling &&
            !$(e.target).closest('#mcp-chat-widget').length && 
            !$(e.target).closest('#mcp-chat-toggle, #mcp-chat-workspace-toggle, #mcp-chat-fab').length) {
            
            // Add delay to prevent immediate closing when opening
            setTimeout(function() {
                if (window.mcpChat.isOpen && !window.mcpChat.toggling) {
                    console.log('Closing chat due to outside click');
                    closeChatWidget();
                }
            }, 100);
        }
    });
    */
    
    // Re-initialize when navigating in single page app
    if (typeof frappe !== 'undefined' && frappe.router && typeof frappe.router.on === 'function') {
        frappe.router.on('change', function() {
            setTimeout(function() {
                if (!$('#mcp-chat-fab').length || !$('#mcp-chat-toggle').length) {
                    addChatIconToNavbar();
                    addChatIconToWorkspace();
                }
            }, 500);
        });
    }
}

/**
 * Handle chat toggle click events
 */
function handleChatToggle(e) {
    e.preventDefault();
    e.stopPropagation();
    e.stopImmediatePropagation();
    
    console.log('handleChatToggle called, current state:', window.mcpChat.isOpen);
    
    // Prevent multiple rapid clicks
    if (window.mcpChat.toggling) {
        console.log('Already toggling, ignoring click');
        return false;
    }
    
    window.mcpChat.toggling = true;
    
    // Use setTimeout to ensure the event doesn't conflict
    setTimeout(function() {
        try {
            if (window.mcpChat.isOpen) {
                console.log('Chat is open, closing it');
                closeChatWidget();
            } else {
                console.log('Chat is closed, opening it');
                openChatWidget();
            }
        } catch (error) {
            console.error('Error toggling chat:', error);
        } finally {
            window.mcpChat.toggling = false;
        }
    }, 10);
    
    return false;
}

/**
 * Toggle chat widget visibility
 */
function toggleChatWidget() {
    console.log('Toggling chat widget. Current state:', window.mcpChat.isOpen);
    
    if (window.mcpChat.isOpen) {
        closeChatWidget();
    } else {
        openChatWidget();
    }
}

/**
 * Open chat widget
 */
function openChatWidget() {
    console.log('=== OPENING CHAT WIDGET ===');
    const widget = $('#mcp-chat-widget');
    const fab = $('#mcp-chat-fab');
    
    console.log('Widget found:', widget.length);
    console.log('FAB found:', fab.length);
    console.log('Widget current styles:', widget.attr('style'));
    
    // Set state first to prevent multiple triggers
    window.mcpChat.isOpen = true;
    console.log('State set to open:', window.mcpChat.isOpen);
    
    // Use jQuery's show() method like Frappe does in container.js, then apply additional styles
    widget.show();
    widget.css({
        'display': 'flex',
        'visibility': 'visible',
        'opacity': '1'
    });
    widget.addClass('show');
    fab.hide();
    
    console.log('Widget display set to flex, FAB hidden');
    console.log('Widget is now visible:', widget.is(':visible'));
    console.log('Widget computed display:', widget.css('display'));
    console.log('Widget after styles:', widget.attr('style'));
    
    // Focus input after animation
    setTimeout(function() {
        $('#mcp-chat-input').focus();
    }, 250);
    
    // Load conversation history if available
    if (window.mcpChat.currentConversationId) {
        loadConversationHistory();
    }
}

/**
 * Close chat widget
 */
function closeChatWidget() {
    console.log('=== CLOSING CHAT WIDGET ===');
    const widget = $('#mcp-chat-widget');
    const fab = $('#mcp-chat-fab');
    
    console.log('Widget found:', widget.length);
    
    // Set state first to prevent multiple triggers
    window.mcpChat.isOpen = false;
    
    // Remove the show class and hide like Frappe does
    widget.removeClass('show');
    widget.css({
        'visibility': 'hidden',
        'opacity': '0'
    });
    widget.hide();
    fab.show();
    
    console.log('Widget hidden, FAB shown');
}

/**
 * Send a chat message
 */
function sendChatMessage() {
    const input = $('#mcp-chat-input');
    const message = input.val().trim();
    
    if (!message || window.mcpChat.isLoading) {
        return;
    }
    
    // Clear input and show user message
    input.val('');
    addMessageToChat('user', message);
    
    // Show loading indicator
    showLoadingMessage();
    
    // Send message to backend
    frappe.call({
        method: 'mcp_task.api.send_chat_message',
        args: {
            message: message,
            conversation_id: window.mcpChat.currentConversationId
        },
        callback: function(response) {
            hideLoadingMessage();
            
            if (response.message && response.message.success) {
                const result = response.message;
                
                // Update conversation ID
                window.mcpChat.currentConversationId = result.conversation_id;
                
                // Add assistant response
                addMessageToChat('assistant', result.response);
            } else {
                addMessageToChat('system', 'Sorry, I encountered an error processing your message. Please try again.');
            }
        },
        error: function() {
            hideLoadingMessage();
            addMessageToChat('system', 'Connection error. Please check your internet connection and try again.');
        }
    });
}

/**
 * Add a message to the chat interface
 */
function addMessageToChat(role, content) {
    const messagesContainer = $('#mcp-chat-messages');
    const timestamp = new Date().toLocaleTimeString();
    
    const messageHtml = `
        <div class="mcp-message mcp-message-${role}">
            <div class="mcp-message-content">${content}</div>
            <div class="mcp-message-timestamp">${timestamp}</div>
        </div>
    `;
    
    messagesContainer.append(messageHtml);
    
    // Scroll to bottom
    messagesContainer.scrollTop(messagesContainer[0].scrollHeight);
    
    // Store message in local state
    window.mcpChat.messages.push({
        role: role,
        content: content,
        timestamp: timestamp
    });
}

/**
 * Show loading message
 */
function showLoadingMessage() {
    window.mcpChat.isLoading = true;
    $('#mcp-chat-send').prop('disabled', true);
    
    const messagesContainer = $('#mcp-chat-messages');
    messagesContainer.append('<div id="mcp-loading-message" class="mcp-message mcp-message-assistant"><div class="mcp-message-content mcp-loading">AI is thinking</div></div>');
    messagesContainer.scrollTop(messagesContainer[0].scrollHeight);
}

/**
 * Hide loading message
 */
function hideLoadingMessage() {
    window.mcpChat.isLoading = false;
    $('#mcp-chat-send').prop('disabled', false);
    $('#mcp-loading-message').remove();
}

/**
 * Load conversation history
 */
function loadConversationHistory() {
    if (!window.mcpChat.currentConversationId) {
        return;
    }
    
    frappe.call({
        method: 'mcp_task.api.get_conversation_history',
        args: {
            conversation_id: window.mcpChat.currentConversationId
        },
        callback: function(response) {
            if (response.message && response.message.success) {
                const messages = response.message.messages;
                
                // Clear current messages (except welcome message)
                $('#mcp-chat-messages .mcp-message').remove();
                
                // Add historical messages
                messages.forEach(function(msg) {
                    addMessageToChat(msg.role, msg.content);
                });
            }
        }
    });
}