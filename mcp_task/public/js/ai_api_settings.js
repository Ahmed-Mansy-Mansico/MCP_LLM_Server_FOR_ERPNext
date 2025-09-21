frappe.ui.form.on('AI API Settings', {
    refresh: function(frm) {
        update_provider_info(frm);
        
        // Add test connection button
        if (frm.doc.api_key && frm.doc.enabled) {
            frm.add_custom_button('Test Connection', function() {
                test_ai_connection(frm);
            });
        }
    },
    
    provider: function(frm) {
        update_provider_info(frm);
        set_provider_defaults(frm);
    }
});

function update_provider_info(frm) {
    const provider = frm.doc.provider;
    let info_html = '';
    
    const provider_info = {
        'Groq (Free)': {
            name: 'Groq',
            url: 'https://console.groq.com/',
            signup: 'https://console.groq.com/login',
            models: 'llama-3.1-70b-versatile, llama-3.1-8b-instant, mixtral-8x7b-32768',
            free_tier: '14,400 requests/day',
            notes: 'Fastest free AI API with excellent Llama models'
        },
        'Claude (Anthropic)': {
            name: 'Claude by Anthropic',
            url: 'https://console.anthropic.com/',
            signup: 'https://console.anthropic.com/',
            models: 'claude-3-5-sonnet-20241022, claude-3-5-haiku-20241022',
            free_tier: 'Paid only (pay-per-use)',
            notes: 'Most intelligent AI, excellent for complex tasks'
        },
        'Hugging Face (Free)': {
            name: 'Hugging Face',
            url: 'https://huggingface.co/settings/tokens',
            signup: 'https://huggingface.co/join',
            models: 'Many open-source models available',
            free_tier: '30,000 characters/month',
            notes: 'Great variety of open-source models'
        },
        'OpenAI (Paid)': {
            name: 'OpenAI',
            url: 'https://platform.openai.com/api-keys',
            signup: 'https://platform.openai.com/signup',
            models: 'gpt-4o, gpt-4o-mini, gpt-3.5-turbo',
            free_tier: 'Paid only (pay-per-use)',
            notes: 'Industry standard, excellent performance'
        },
        'Cohere (Free)': {
            name: 'Cohere',
            url: 'https://dashboard.cohere.ai/api-keys',
            signup: 'https://dashboard.cohere.ai/register',
            models: 'command, command-light',
            free_tier: '1000 calls/month',
            notes: 'Good for text generation and analysis'
        },
        'Together AI (Free)': {
            name: 'Together AI',
            url: 'https://api.together.xyz/settings/api-keys',
            signup: 'https://api.together.xyz/signup',
            models: 'Llama-2, Mixtral, CodeLlama variants',
            free_tier: '$5 free credits',
            notes: 'Various open-source models'
        }
    };
    
    const info = provider_info[provider];
    
    if (info) {
        info_html = `
            <div class="provider-info-card">
                <h5><strong>${info.name}</strong></h5>
                
                <div class="info-row">
                    <strong>🔗 Get API Key:</strong> 
                    <a href="${info.url}" target="_blank">${info.url}</a>
                </div>
                
                <div class="info-row">
                    <strong>📝 Sign Up:</strong> 
                    <a href="${info.signup}" target="_blank">${info.signup}</a>
                </div>
                
                <div class="info-row">
                    <strong>🤖 Models:</strong> ${info.models}
                </div>
                
                <div class="info-row">
                    <strong>🆓 Free Tier:</strong> 
                    <span class="badge ${info.free_tier.includes('Paid only') ? 'badge-warning' : 'badge-success'}">
                        ${info.free_tier}
                    </span>
                </div>
                
                <div class="info-row">
                    <strong>ℹ️ Notes:</strong> ${info.notes}
                </div>
                
                ${provider === 'Groq (Free)' ? `
                    <div class="alert alert-info">
                        <strong>Recommended for free usage!</strong><br>
                        Groq offers the fastest inference and most generous free tier.
                    </div>
                ` : ''}
                
                <div class="mt-3">
                    <strong>Setup Steps:</strong>
                    <ol>
                        <li>Click the "Get API Key" link above</li>
                        <li>Sign up or log in to your account</li>
                        <li>Generate an API key</li>
                        <li>Copy and paste it in the "API Key" field above</li>
                        <li>Save this form and test the connection</li>
                    </ol>
                </div>
            </div>
            
            <style>
                .provider-info-card {
                    background: #f8f9fa;
                    padding: 15px;
                    border-radius: 8px;
                    border: 1px solid #dee2e6;
                    margin-top: 10px;
                }
                .info-row {
                    margin: 8px 0;
                }
                .badge-success {
                    background-color: #28a745;
                    color: white;
                    padding: 4px 8px;
                    border-radius: 4px;
                    font-size: 0.85em;
                }
                .badge-warning {
                    background-color: #ffc107;
                    color: #212529;
                    padding: 4px 8px;
                    border-radius: 4px;
                    font-size: 0.85em;
                }
            </style>
        `;
    }
    
    frm.get_field('provider_info').$wrapper.html(info_html);
}

function set_provider_defaults(frm) {
    const provider = frm.doc.provider;
    
    const defaults = {
        'Groq (Free)': {
            api_base_url: 'https://api.groq.com',
            model: 'llama-3.1-70b-versatile',
            rate_limit_per_minute: 20
        },
        'Claude (Anthropic)': {
            api_base_url: 'https://api.anthropic.com',
            model: 'claude-3-5-sonnet-20241022',
            rate_limit_per_minute: 60
        },
        'OpenAI (Paid)': {
            api_base_url: 'https://api.openai.com',
            model: 'gpt-4o-mini',
            rate_limit_per_minute: 60
        },
        'Hugging Face (Free)': {
            api_base_url: 'https://api-inference.huggingface.co',
            model: 'microsoft/DialoGPT-medium',
            rate_limit_per_minute: 10
        }
    };
    
    const provider_defaults = defaults[provider];
    
    if (provider_defaults) {
        if (!frm.doc.api_base_url) {
            frm.set_value('api_base_url', provider_defaults.api_base_url);
        }
        if (!frm.doc.model) {
            frm.set_value('model', provider_defaults.model);
        }
        if (!frm.doc.rate_limit_per_minute) {
            frm.set_value('rate_limit_per_minute', provider_defaults.rate_limit_per_minute);
        }
    }
}

function test_ai_connection(frm) {
    frappe.call({
        method: 'mcp_task.api.test_ai_connection',
        args: {
            settings_name: frm.doc.name
        },
        callback: function(r) {
            if (r.message && r.message.success) {
                frappe.msgprint({
                    title: 'Connection Successful!',
                    message: `
                        <div>
                            <strong>✅ ${frm.doc.provider} connection successful!</strong><br>
                            Model: ${r.message.model || 'Unknown'}<br>
                            Response: "${r.message.response || 'Test response received'}"
                        </div>
                    `,
                    indicator: 'green'
                });
            } else {
                frappe.msgprint({
                    title: 'Connection Failed',
                    message: `
                        <div>
                            <strong>❌ Connection test failed</strong><br>
                            Error: ${r.message ? r.message.error : 'Unknown error'}<br><br>
                            Please check your API key and try again.
                        </div>
                    `,
                    indicator: 'red'
                });
            }
        },
        error: function() {
            frappe.msgprint({
                title: 'Connection Error',
                message: 'Failed to test connection. Please check your settings and try again.',
                indicator: 'red'
            });
        }
    });
}