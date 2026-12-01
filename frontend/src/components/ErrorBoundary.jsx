import React from "react";

export class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, message: "" };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, message: error?.message || "Unexpected rendering error." };
  }

  render() {
    if (this.state.hasError) {
      return (
        <div role="alert" className="m-4 p-4 rounded-2xl bg-[#FFFFFF] border border-[#E76F51] text-[#263238] shadow-sm">
          <h2 className="text-sm font-semibold text-[#9E351B]">Module Error</h2>
          <p className="text-xs mt-1 text-[#455A64]">{this.state.message}</p>
          <button
            type="button"
            onClick={() => this.setState({ hasError: false, message: "" })}
            className="mt-3 px-3.5 py-2 rounded-xl bg-[#E76F51] hover:bg-[#D45E41] text-xs font-semibold text-white min-h-[36px]"
          >
            Retry View
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}
