
document.addEventListener("DOMContentLoaded", () => {

    const menuToggle =
        document.getElementById("menuToggle");

    const sidebarOverlay =
        document.getElementById("sidebarOverlay");

    const mobile =
        window.matchMedia("(max-width: 768px)");

    function atualizarEstadoMenu() {

        const aberto = mobile.matches
            ? document.body.classList.contains("sidebar-open")
            : !document.body.classList.contains("sidebar-collapsed");

        menuToggle?.setAttribute(
            "aria-expanded",
            String(aberto)
        );

    }

    function alternarMenu() {

        if (mobile.matches) {

            document.body.classList.toggle(
                "sidebar-open"
            );

        } else {

            document.body.classList.toggle(
                "sidebar-collapsed"
            );

        }

        atualizarEstadoMenu();

    }

    function fecharMenuMobile() {

        document.body.classList.remove(
            "sidebar-open"
        );

        atualizarEstadoMenu();

    }

    if (menuToggle) {

        menuToggle.addEventListener(
            "click",
            alternarMenu
        );

    }

    if (sidebarOverlay) {

        sidebarOverlay.addEventListener(
            "click",
            fecharMenuMobile
        );

    }

    document.addEventListener("keydown", (event) => {

        if (event.key === "Escape") {

            fecharMenuMobile();

        }

    });

    mobile.addEventListener("change", () => {

        document.body.classList.remove(
            "sidebar-open",
            "sidebar-collapsed"
        );

        atualizarEstadoMenu();

    });

    atualizarEstadoMenu();

});
