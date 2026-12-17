/** @odoo-module */

import { registry } from "@web/core/registry";
import { standardWidgetProps } from "@web/views/widgets/standard_widget_props";
import { useService } from "@web/core/utils/hooks";
import { Component, t, useProps } from "@odoo/owl";

export class ICTEmployeeChat extends Component {
    static template = "ict.OpenChat";

    props = useProps(standardWidgetProps);

    setup() {
        super.setup();
        console.log("PROPS RECIBIDAS:", this.props.record.user_id.raw_value);
        this.mailStore = useService("mail.store");
    }

    openChat() {
        const userId = this.props.record.user_id.raw_value;
        this.mailStore.openChat({ userId });
    }
}

export const ictEmployeeChat = {
    component: ICTEmployeeChat,
};
registry.category("view_widgets").add("ict_employee_chat", ictEmployeeChat);