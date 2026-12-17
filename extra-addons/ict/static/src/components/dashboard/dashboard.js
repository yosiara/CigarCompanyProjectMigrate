/** @odoo-module **/
import { Component, proxy, onWillStart } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class ICTDashboard extends Component {
    static template = "ict.Dashboard";

    setup() {
        this.orm = useService("orm");

        // proxy() sustituye a reactive() y a useState()
        this.state = proxy({
            stats: {
                total_employees: 0,
                total_computers: 0,
                total_phones: 0,
                active_services: 0,
                computers_by_state: [],
                recent_assignments: [],
            },
            loading: true,
        });

        onWillStart(async () => {
            await this.loadDashboardData();
        });
    }

    async loadDashboardData() {
        try {
            const stats = await this.orm.call("ict.reports", "get_dashboard_stats", []);
            Object.assign(this.state.stats, stats);
            this.state.loading = false;
        } catch (error) {
            console.error("Error loading dashboard:", error);
            this.state.loading = false;
        }
    }

    getStatusClass(state) {
        const classes = {
            available: "text-success",
            assigned: "text-primary",
            repair: "text-warning",
            retired: "text-danger",
        };
        return classes[state] || "text-secondary";
    }
}

registry.category("actions").add("ict_dashboard", ICTDashboard);