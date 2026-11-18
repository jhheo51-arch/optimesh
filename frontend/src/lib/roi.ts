export type RoiInputs={tools:number;engineers:number;hoursPerToolEngineerMonth:number;reductionPercent:number;hoursPerManMonth:number;hourlyCost:number};
export function calculateRoi(input:RoiInputs){
 const values=Object.values(input);if(values.some(n=>!Number.isFinite(n)||n<=0)||!Number.isInteger(input.tools)||!Number.isInteger(input.engineers)||input.reductionPercent>100)return null;
 const hours=input.tools*input.engineers*input.hoursPerToolEngineerMonth*12*input.reductionPercent/100;
 if(!Number.isFinite(hours)||hours>input.engineers*input.hoursPerManMonth*12)return null;
 const manMonths=hours/input.hoursPerManMonth,cost=hours*input.hourlyCost;
 return Number.isFinite(manMonths)&&Number.isFinite(cost)?{hours,manMonths,cost}:null;
}
