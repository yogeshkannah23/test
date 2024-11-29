$(document).ready(function (){
   
    const currentPath = window.location.pathname;

    if (currentPath === "/app/home") {
        let sidebar_wrapper = $(".layout-side-section");
        sidebar_wrapper.toggle();
    }

}
)
