$(document).ready(function (){
   
    const currentPath = window.location.pathname;

    if (currentPath === "/app/home") {
        let sidebar_wrapper = $(".layout-side-section");
        sidebar_wrapper.toggle();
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
)
frappe.router.on('change', function () {
    console.log("Route changed to:", frappe.get_route());
    if (frappe.get_route().join('/') === 'home') {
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
});
