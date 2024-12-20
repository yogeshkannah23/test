$(document).ready(function (){
    hide_action_button_help_me()
    hide_create_workspace_and_edit()
    hide_dashboard_menu()
});


frappe.router.on('change', function () {
    
    hide_action_button_help_me()
    hide_create_workspace_and_edit()
    hide_dashboard_menu()
});

function hide_action_button_help_me(){
    $(document).ready(function () {
        document.querySelectorAll('.actions-btn-group .btn').forEach(element => {
            element.style.backgroundColor = 'yellow !important'; // Example: Change the background color
        });
        $(document).on('click', '.actions-btn-group .btn', function() {
            
            $('.dropdown-divider.user-action').css({
                'display': 'none'
            })
            $('.grey-link.dropdown-item .menu-item-label[data-label="Help"]').closest('a').css({
                'display': 'none'
            })
        })

    })
    
}    

function hide_create_workspace_and_edit(){
    home_page_url = ['home', 'Workspaces/Home']
    if (frappe.get_route()){
        if (home_page_url.includes(frappe.get_route().join('/'))) {
            setTimeout(() => {
                var currentUser = frappe.boot.user.name;
                if (currentUser !== 'Administrator') {
                    document.querySelector('.custom-actions').classList.add('hide');
                    const element = document.querySelector('[data-label="modifier"]');
                    if (element) {
                        element.classList.add('hide');
                    }
                }
            }, 25);
            const observer = new MutationObserver((mutationsList) => {
                for (const mutation of mutationsList) {
                    if (mutation.type === 'childList') {
                        const button = document.querySelector('button[data-label="Create%20Workspace"]');
                        const element = document.querySelector('[data-label="modifier"]');
    
                        if (button || element) {
                            var currentUser = frappe.boot.user.name;
                            if (currentUser !== 'Administrator') {
                                document.querySelector('.custom-actions').classList.add('hide');
                                const element = document.querySelector('[data-label="modifier"]');
                                if (element) {
                                    element.classList.add('hide');
                                }
                            }
                            observer.disconnect();
                            break;
                        }
                    }
                }
            });
            observer.observe(document.body, { childList: true, subtree: true });
        }
    }
    
}

function hide_dashboard_menu(){
    if (frappe.get_route()){
        if (frappe.get_route().join('/') === 'dashboard-view/Survey') {
            const observer = new MutationObserver((mutationsList, observer) => {
                const menuBtnGroup = document.querySelector('.menu-btn-group');
                if (menuBtnGroup) {
                    var currentUser = frappe.boot.user.name;
                if (currentUser !== 'Administrator') {
                    $('.menu-btn-group').css({
                        display: 'none'
                    })
                    observer.disconnect();
                }
                    
                }
            });
            
            observer.observe(document.body, { childList: true, subtree: true });
        }
    }
    
}