import powerbi from "powerbi-visuals-api";
import IVisual = powerbi.extensibility.visual.IVisual;
import VisualConstructorOptions = powerbi.extensibility.visual.VisualConstructorOptions;
import VisualUpdateOptions = powerbi.extensibility.visual.VisualUpdateOptions;
declare const require: (path: string) => any;

export class Visual implements IVisual {
    constructor(options: VisualConstructorOptions) {
        require("./app.js")(options.element, require("./geo.json"), require("./city.json"));
    }
    public update(options: VisualUpdateOptions) {
        // The map resizes itself; data is bundled in this version
    }
}
